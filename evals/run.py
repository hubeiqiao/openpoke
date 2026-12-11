"""Command-line entry point for OpenPoke routing evaluation."""

import argparse
import asyncio
import hashlib
import json
import math
import os
import subprocess
import sys
from pathlib import Path

from .offline import FIXTURES, evaluate, markdown, result_json

ROOT = Path(__file__).resolve().parents[1]
CASE_GROUPS = {"all", "pilot", "search_rescue", "search_rescue_heldout", "search_rescue_blind"}
PILOT_CASES = (
    "pause_sump_pump", "pause_alice_orthotics", "resume_mahjong_dues",
    "landlord_threads_no_overlap", "alice_childcare_invoice", "kayak_waiver_reply",
    "new_alice_volunteer_request", "new_bike_tuneup",
    "ambiguous_alice_form", "ambiguous_dentist_reminder",
)


def _write(stem: str, data: str, table: str, *, results: Path = ROOT / "evals" / "results") -> None:
    results.mkdir(parents=True, exist_ok=True)
    for extension, content in (("json", data), ("md", table)):
        path = results / f"{stem}.{extension}"
        path.write_text(content, encoding="utf-8")
        print(f"Wrote {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")


def _offline(sha: str, experiments: bool):
    if experiments:
        from .experiments import evaluate_experiments, experiment_markdown, experiment_overview

        report = evaluate_experiments(sha)
        _write(f"offline-experiments-{sha}", result_json(report), experiment_markdown(report))
        print(experiment_overview(report), end="")
    else:
        report = evaluate(sha)
        table = markdown(report)
        _write(f"offline-{sha}", result_json(report), table)
        print(table, end="")


def _case_selectors(requested):
    return [token.strip() for value in requested for token in value.split(",")]


def _select_cases(requested, cases, rescue_cases=(), heldout_cases=(), blind_cases=()):
    by_id = {case["case_id"]: case for case in [*cases, *rescue_cases, *heldout_cases, *blind_cases]}
    groups = {
        "all": [case["case_id"] for case in cases],
        "pilot": PILOT_CASES,
        "search_rescue": [case["case_id"] for case in rescue_cases],
        "search_rescue_heldout": [case["case_id"] for case in heldout_cases],
        "search_rescue_blind": [case["case_id"] for case in blind_cases],
    }
    ids = [case_id for key in _case_selectors(requested) for case_id in groups.get(key, (key,))]
    if len(ids) != len(set(ids)):
        raise ValueError("Case IDs must be unique")
    try:
        return [by_id[case_id] for case_id in ids]
    except KeyError as exc:
        raise ValueError(f"Unknown case: {exc.args[0]}") from None


def _live_run_label(requested, cases, model, versions, sizes, runs, *, source_hash=None):
    from .trials import case_fingerprint, source_fingerprint

    selectors = _case_selectors(requested)
    case_set = "-".join(selectors) if set(selectors) <= CASE_GROUPS else "custom"
    identity = ([case_fingerprint(case) for case in cases], source_hash or source_fingerprint(), model, versions, sizes, runs)
    digest = hashlib.sha256(json.dumps(identity, separators=(",", ":")).encode()).hexdigest()[:12]
    return f"{case_set}-{digest}"


def _spend_estimates(rows, versions, price, calibration, estimate):
    per_version = {}
    for version in versions:
        trials = [trial for trial in rows if trial["version"] == version]
        typical = estimate(trials, price, calibration=calibration)["estimated_usd"]
        peak = max(estimate([trial], price, calibration=calibration)["estimated_usd"] for trial in trials)
        per_version[version] = {
            "mean_usd_per_trial": typical / len(trials),
            "largest_usd_per_trial": peak,
            "reserved_usd_per_trial": 2 * peak,
        }
    return per_version


def _live(args, sha: str, parser):
    from .calibration import Calibration
    from .live import VERSIONS, Price, cost_line, estimate, live_markdown, live_overview, run_matrix, summarize
    from .search_rescue import BLIND_FIXTURES, FIXTURES as RESCUE_FIXTURES, HELDOUT_FIXTURES
    from .trials import SpendCap, SpendLimitReached, case_fingerprint, source_fingerprint

    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    rescue_fixtures = json.loads(RESCUE_FIXTURES.read_text(encoding="utf-8"))
    heldout_fixtures = json.loads(HELDOUT_FIXTURES.read_text(encoding="utf-8"))
    blind_fixtures = json.loads(BLIND_FIXTURES.read_text(encoding="utf-8"))
    versions = tuple(version.strip() for version in args.versions.split(","))
    try:
        cases = _select_cases(
            args.cases, fixtures["cases"], rescue_fixtures["cases"], heldout_fixtures["cases"], blind_fixtures["cases"],
        )
        sizes = tuple(int(value) for value in args.sizes.split(","))
    except ValueError as exc:
        parser.error(str(exc))
    if len(versions) != len(set(versions)) or any(version not in VERSIONS for version in versions):
        parser.error(f"Versions must be a unique list drawn from {','.join(VERSIONS)}")
    if len(sizes) != len(set(sizes)) or any(size < 2 or size > 2000 for size in sizes) or args.runs < 1:
        parser.error("Choose unique sizes between 2 and 2000 and a positive run count")
    if args.jobs < 1:
        parser.error("Choose a positive worker count")
    if args.max_cost is not None and (not math.isfinite(args.max_cost) or args.max_cost < 0):
        parser.error("Supply a nonnegative finite --max-cost in USD")
    if any(case["task_type"] == "search_rescue" for case in cases) and min(sizes) < 10:
        parser.error("Search-rescue layouts require at least 10 agents")
    rates = args.input_price_per_million, args.output_price_per_million
    if any(rate is not None for rate in rates) and not all(
        rate is not None and math.isfinite(rate) and rate >= 0 for rate in rates
    ):
        parser.error("Supply both nonnegative USD prices per million tokens")
    price = Price(*rates) if rates[0] is not None else None
    if not (args.dry_run or args.estimate_only) and price is None:
        parser.error("Live requests require both prices for the preflight estimate")
    calibration = None
    calibration_sources = {}
    if bool(args.calibrate_from) != bool(args.calibration_reference):
        parser.error("Supply both --calibrate-from and --calibration-reference")
    if args.calibrate_from:
        try:
            provider_report = json.loads(args.calibrate_from.read_text(encoding="utf-8"))
            reference_report = json.loads(args.calibration_reference.read_text(encoding="utf-8"))
            calibration = Calibration.from_reports(provider_report, reference_report)
            calibration_sources = {
                "provider": {"file": args.calibrate_from.name, "commit": provider_report.get("source_sha")},
                "reference": {"file": args.calibration_reference.name, "commit": reference_report.get("source_sha")},
            }
            if calibration.model != args.model or not all(calibration.covers(version) for version in versions):
                raise ValueError("Calibration must cover the requested model and versions")
        except (OSError, ValueError) as exc:
            parser.error(str(exc))

    suffix = "dry" if args.dry_run else "provider"
    source_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    source_hash = source_fingerprint()
    label = _live_run_label(args.cases, cases, args.model, versions, sizes, args.runs, source_hash=source_hash)
    stem = f"live-{suffix}-{sha}-{label}"
    journal = (args.journal or ROOT / "evals" / "results" / f"{stem}.jsonl").resolve()
    if journal.suffix != ".jsonl":
        parser.error("The trial journal must have a .jsonl suffix")
    if args.journal:
        stem = f"{stem}-{journal.stem}"
    tracking = {
        "journal": journal, "source_sha": source_sha, "source_hash": source_hash,
        "progress": lambda line: print(line, flush=True),
    }
    repeats = 1 if args.estimate_only or not args.dry_run else args.runs
    scripted = asyncio.run(run_matrix(
        cases, versions, sizes, repeats, args.model, jobs=args.jobs,
        **(tracking if args.dry_run and not args.estimate_only else {}),
    ))
    budget = estimate(scripted, price, args.runs if repeats == 1 else 1, calibration)
    if args.estimate_only or not args.dry_run:
        print(cost_line(args.model, budget), flush=True)
        method = budget["calibration_method"] or "Scripted serialized UTF-8 sizes at four bytes per token"
        print(f"Estimate method · {method}. Prices are supplied by the caller.", flush=True)
    if args.estimate_only:
        return
    rows = scripted
    per_version = _spend_estimates(scripted, versions, price, calibration, estimate) if price else {}
    spend = None
    stop = None
    if not args.dry_run:
        # This branch is entered only for a deliberate provider run. It never loads .env.
        key = os.environ.get("OPENROUTER_API_KEY")
        if not key:
            parser.error("Set OPENROUTER_API_KEY for a provider run, or use --dry-run")
        if args.max_cost is not None:
            reservations = {version: values["reserved_usd_per_trial"] for version, values in per_version.items()}
            spend = SpendCap(args.max_cost, price, reservations)
        try:
            rows = asyncio.run(run_matrix(
                cases, versions, sizes, args.runs, args.model,
                api_key=key, price=price, jobs=args.jobs, spend=spend, **tracking,
            ))
        except SpendLimitReached as error:
            rows = error.rows
            stop = str(error)
    report = summarize(rows, versions, args.model, budget, dry_run=args.dry_run)
    report["spend"] = {
        "max_cost_usd": args.max_cost,
        "computed_usd": spend.computed_usd if spend else report["actual_usage"]["computed_cost"]["total"],
        "unmetered_calls": spend.unmetered_calls if spend else None,
        "stop_reason": stop,
        "estimate_method": budget["calibration_method"] or "Scripted serialized UTF-8 sizes at four bytes per token",
        "reservation_method": "Twice the largest estimated trial per version in the requested matrix",
        "calibration_sources": calibration_sources,
        "per_version": per_version,
    }
    report.update(source_sha=sha, fixture_version=fixtures["version"], case_set=_case_selectors(args.cases))
    report["provenance"] = {
        "commit": source_sha, "versions": list(versions), "case_sets": report["case_set"],
        "source_fingerprint": source_hash,
        "case_fingerprints": {case["case_id"]: case_fingerprint(case) for case in cases},
    }
    if report["search_rescue"]["by_case"]:
        report["search_rescue"]["fixture_version"] = rescue_fixtures["version"]
        heldout_ids = {case["case_id"] for case in heldout_fixtures["cases"]}
        if heldout_ids.intersection(case["case_id"] for case in cases):
            report["search_rescue"]["heldout_fixture_version"] = heldout_fixtures["version"]
        blind_ids = {case["case_id"] for case in blind_fixtures["cases"]}
        if blind_ids.intersection(case["case_id"] for case in cases):
            report["search_rescue"]["blind_fixture_version"] = blind_fixtures["version"]
    _write(stem, result_json(report), live_markdown(report), results=journal.parent)
    print(live_overview(report), end="")
    if spend is not None:
        print(f"Journal computed cost · ${spend.computed_usd:.6f}")
    if stop:
        print(f"{stop} Journal saved for resume.", file=sys.stderr)
        raise SystemExit(1)


def _audit(args, parser):
    from .live import Price
    from .pilot_audit import audit_markdown, regrade_saved

    rates = args.input_price_per_million, args.output_price_per_million
    if not all(math.isfinite(value) and value >= 0 for value in rates):
        parser.error("Supply two nonnegative finite prices")
    pilot = json.loads(args.pilot.read_text(encoding="utf-8"))
    if pilot["dry_run"]:
        parser.error("Supply a saved provider pilot")
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    report = regrade_saved(pilot, cases, Price(*rates))
    table = audit_markdown(report)
    _write(f"audit-{args.pilot.stem}", result_json(report), table)
    print(table.split("## Trial-level decisions", 1)[0], end="")


def _regrade(source):
    from .regrade import regrade_markdown, regrade_report
    from .search_rescue import BLIND_FIXTURES, FIXTURES as RESCUE_FIXTURES, HELDOUT_FIXTURES

    saved = json.loads(source.read_text(encoding="utf-8"))
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    rescue = json.loads(RESCUE_FIXTURES.read_text(encoding="utf-8"))
    if saved.get("search_rescue", {}).get("fixture_version") == rescue["version"]:
        cases.extend(rescue["cases"])
    heldout = json.loads(HELDOUT_FIXTURES.read_text(encoding="utf-8"))
    if saved.get("search_rescue", {}).get("heldout_fixture_version") == heldout["version"]:
        cases.extend(heldout["cases"])
    blind = json.loads(BLIND_FIXTURES.read_text(encoding="utf-8"))
    if saved.get("search_rescue", {}).get("blind_fixture_version") == blind["version"]:
        cases.extend(blind["cases"])
    report = regrade_report(saved, cases, source.name)
    table = regrade_markdown(report)
    # Compact each decision so large traces produce small regrades.
    header = result_json({key: value for key, value in report.items() if key != "trials"}).rstrip()
    rows = ",\n".join("    " + json.dumps(row, separators=(",", ":")) for row in report["trials"])
    data = f'{header[:-1].rstrip()},\n  "trials": [\n{rows}\n  ]\n}}\n'
    _write(f"{source.stem}-regraded", data, table, results=source.resolve().parent)
    print(table, end="")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    offline = modes.add_parser("offline")
    offline.add_argument("--experiments", action="store_true")
    live = modes.add_parser("live")
    live.add_argument("--model", required=True)
    live.add_argument("--cases", nargs="+", default=["all"], help="all, pilot, search_rescue, search_rescue_heldout, search_rescue_blind, or case IDs")
    live.add_argument("--versions", default="upstream,last8,fix")
    live.add_argument("--sizes", default="2,10,100,500")
    live.add_argument("--runs", type=int, default=1)
    live.add_argument("--jobs", type=int, default=1, help="Number of isolated trial workers")
    live.add_argument("--journal", type=Path, help="Resume from this JSONL journal and write reports beside it")
    live.add_argument("--dry-run", action="store_true")
    live.add_argument("--estimate-only", action="store_true")
    live.add_argument("--input-price-per-million", type=float)
    live.add_argument("--output-price-per-million", type=float)
    live.add_argument("--max-cost", type=float, help="Stop admitting live trials beyond this computed USD budget")
    live.add_argument("--calibrate-from", type=Path)
    live.add_argument("--calibration-reference", type=Path)
    audit = modes.add_parser("audit-pilot")
    audit.add_argument("pilot", type=Path)
    audit.add_argument("--input-price-per-million", type=float, required=True)
    audit.add_argument("--output-price-per-million", type=float, required=True)
    regrade = modes.add_parser("regrade", help="Regrade a saved live report without running a model")
    regrade.add_argument("report", type=Path)
    metric_audit = modes.add_parser("audit-metrics", help="Score independent metrics from saved live reports")
    metric_audit.add_argument("reports", type=Path, nargs="+")
    metric_audit.add_argument("--output-dir", type=Path, required=True)
    metric_audit.add_argument("--sample", type=Path)
    args = parser.parse_args()

    if args.mode == "regrade":
        _regrade(args.report)
        return
    if args.mode == "audit-metrics":
        from .metrics_audit import audit_reports

        audit_reports(args.reports, args.output_dir, args.sample)
        return
    sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    if args.mode == "offline":
        _offline(sha, args.experiments)
    elif args.mode == "live":
        _live(args, sha, live)
    else:
        _audit(args, audit)


if __name__ == "__main__":
    main()
