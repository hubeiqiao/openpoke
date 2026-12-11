"""Audit existing live reports without running a model or modifying the sources."""

import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

from .delivery_checks import REVISED_DELIVERY_CHECKS
from .metrics import metric_summary, metric_table, trial_metrics
from .offline import FIXTURES
from .search_rescue import BLIND_FIXTURES, FIXTURES as RESCUE_FIXTURES, HELDOUT_FIXTURES


def _load_cases():
    return {
        case["case_id"]: case
        for path in (FIXTURES, RESCUE_FIXTURES, HELDOUT_FIXTURES, BLIND_FIXTURES)
        for case in json.loads(path.read_text(encoding="utf-8"))["cases"]
    }


def historical_cases(saved):
    """Read the cases originally supplied to the saved run, when available."""
    sha = saved.get("source_sha", "")
    if not re.fullmatch(r"[0-9a-f]{7,40}", sha):
        return {}
    cases = {}
    for fixture in (FIXTURES, RESCUE_FIXTURES, HELDOUT_FIXTURES, BLIND_FIXTURES):
        try:
            contents = subprocess.check_output(
                ["git", "show", f"{sha}:evals/fixtures/{fixture.name}"],
                cwd=FIXTURES.parents[2], stderr=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError:
            continue
        cases.update((case["case_id"], case) for case in json.loads(contents)["cases"])
    return cases


def historical_rubric(saved):
    """Read the fixture text actually used by the historical deterministic executor."""
    return {case_id: case["expected"] for case_id, case in historical_cases(saved).items()}


def regrade_metrics(saved, cases, source, *, historical=None):
    rows = []
    samples = []
    historical = historical or {}
    for trial in saved["trials"]:
        row = {key: trial[key] for key in ("case_id", "task_type", "version", "size", "run", "outcome")}
        case = cases[trial["case_id"]]
        values = trial_metrics(case, trial, historical_expected=historical.get(row["case_id"]))
        delivery = values.pop("delivery_evidence")
        row.update(values)
        rows.append(row)
        if row["task_type"] == "new_task":
            samples.append({
                **row, "source": source, "messages": trial.get("final_user_visible_messages"), "evidence": delivery[0],
            })
    return {"source": source, "summary": metric_summary(rows), "trials": rows}, samples


def report_markdown(report):
    return "\n".join([
        "# Independent metrics regrade", "",
        f"Source `{report['source']}`.", "",
        *metric_table(report["summary"]), "",
        "Pass counts are over trials with known evidence. Unintended writes include off-target mutations "
        "and repeated or reversed state transitions "
        "over trials with a write log. A dash marks a metric with no applicable or recorded evidence. Historical "
        "combined is the saved outcome. New combined is unavailable when a required metric is missing.",
        "",
        "Each trial labels metrics as observed from recorded events, reconstructed from recorded evidence, or unavailable.",
        "",
        "Archived delivery attribution uses recognizable fixture text from the deterministic executor when available. "
        "The saved reports lack callback timing, so ambiguous attribution is recorded as unknown.", "",
    ])


def _sample(group):
    """Prefer one record per source and keep route failures visible among delivery passes."""
    ordered = sorted(group, key=lambda row: (row["routing_success"] is not False, row["size"], row["run"], row["version"]))
    by_source = {}
    for row in ordered:
        by_source.setdefault(row["source"], row)
    chosen = list(by_source.values())[:2]
    return (chosen + [row for row in ordered if row not in chosen])[:2]


def sample_markdown(samples):
    lines = [
        "# New-task delivery audit sample", "",
        "Two delivery passes and two failures per case when available, sampled across the saved runs. "
        "The messages appear as recorded. A complete check must be satisfied within a single message.", "",
    ]
    grouped = defaultdict(list)
    for sample in samples:
        grouped[sample["case_id"]].append(sample)

    for case, group in sorted(grouped.items()):
        lines.extend([f"## `{case}`", ""])
        if case in REVISED_DELIVERY_CHECKS:
            lines.extend([f"**Delivery check revised.** {REVISED_DELIVERY_CHECKS[case]}", ""])
        for passed in (True, False):
            label = "Pass" if passed else "Fail"
            chosen = _sample([row for row in group if row["delivery_success"] is passed])
            if not chosen:
                lines.extend([f"No saved {label.lower()} trials.", ""])
            elif len(chosen) == 1:
                lines.extend([f"Only one saved {label.lower()} trial.", ""])
            for row in chosen:
                route = "pass" if row["routing_success"] else "fail"
                lines.extend([
                    f"### {label} · {row['source']} · {row['version']} · {row['size']} agents · run {row['run']}",
                    "",
                    f"Routing {route}. Delivery producer {row['delivery_producer'] or '—'}.",
                    "",
                ])
                if not row["messages"]:
                    lines.extend(["No user-visible messages.", ""])
                for message, evidence in zip(row["messages"] or [], row["evidence"]["messages"], strict=True):
                    lines.extend([f"Message {evidence['index'] + 1}", ""])
                    lines.extend(f"    {line}".rstrip() for line in message.splitlines())
                    lines.append("")
                    matches = ", ".join(f"{key} = {value}" for key, value in evidence["groups"].items()) or "none"
                    missing = ", ".join(evidence["missing"]) or "none"
                    lines.extend([f"Matched {evidence['rubric']} checks · {matches}", "", f"Missing · {missing}", ""])
    return "\n".join(lines)


def _write_new(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(contents)
    print(f"Wrote {path}")


def audit_reports(sources: list[Path], output: Path, sample: Path | None):
    cases = _load_cases()
    samples = []
    for source in sources:
        saved = json.loads(source.read_text(encoding="utf-8"))
        original = historical_cases(saved)
        historical = {case_id: case["expected"] for case_id, case in original.items()}
        report, selected = regrade_metrics(saved, {**cases, **original}, source.name, historical=historical)
        samples.extend(selected)
        stem = f"{source.stem}-metrics-regraded"
        _write_new(output / f"{stem}.json", json.dumps(report, separators=(",", ":")) + "\n")
        _write_new(output / f"{stem}.md", report_markdown(report))
        print(report_markdown(report), end="")
    if sample is not None:
        _write_new(sample, sample_markdown(samples))
