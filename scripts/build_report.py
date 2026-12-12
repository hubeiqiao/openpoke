#!/usr/bin/env python3
"""Build a local, static report from the saved evaluation artifacts."""

import argparse
import json
import os
import re
from decimal import Decimal
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evals" / "results"
TITLE = "OpenPoke: Fixing Execution Agent Overload"
COHORTS = {"rescue": "Original", "heldout": "Held-out", "blind": "Blind"}
VERSIONS = {"upstream": "Original", "last8": "Newest agents", "fix": "Fix", "fix_reform": "Fix + reformulation"}
TASKS = ("required_reuse", "preferred_reuse", "new_task", "ambiguous")
ROUTING_COLUMNS = ["Version", "Required reuse", "Preferred reuse", "New task", "Ambiguous", "Created on required reuse"]
ARTIFACTS = {
    "main": "live-provider-5c3b83f.json",
    "stage1": "live-provider-ccd1b8e-stage1-rescue.json",
    "stage1_journal": "live-provider-ccd1b8e-stage1-rescue.jsonl",
    "decision": "reformulation-decision-ccd1b8e.md",
    "guard": "guard-audit-1e31be7.md",
    "stage2": "live-provider-ccd1b8e-stage2-fix44.json",
    "stage2_journal": "live-provider-ccd1b8e-stage2-fix44.jsonl",
    "stage2_summary": "stage2-fix-ccd1b8e.md",
    "grading": "grading-fixes-c13.md",
    "unfrozen": "live-provider-bd660f1-search_rescue-search_rescue_heldout-a66caa488aa5-UNFROZEN.jsonl",
}


def load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def changed_reminders(turn):
    before, after = turn["reminders_before"], turn["reminders_after"]
    return sum(before.get(key) != after.get(key) for key in before.keys() | after.keys())


def main_comparison(report):
    trials = report["trials"]
    largest = max(trial["size"] for trial in trials)
    by_version = {}
    for version in report["versions"]:
        selected = [trial for trial in trials if trial["version"] == version]
        groups = {task: [trial for trial in selected if trial["task_type"] == task] for task in TASKS}
        ambiguous = groups["ambiguous"]
        changes = [changed_reminders(trial["audit"][0]) for trial in ambiguous]
        largest_trials = [trial for trial in selected if trial["size"] == largest]
        input_tokens = sum(call["prompt_tokens"] for trial in largest_trials for call in trial["calls"])
        by_version[version] = {
            "trials": len(selected),
            "routing": sum(trial["routing"] for trial in selected),
            "routing_by_task": {
                task: {"correct": sum(row["routing"] for row in rows), "trials": len(rows)}
                for task, rows in groups.items()
            },
            "required_reuse_creations": sum(
                any(event["stage"] == "submitted" and event["action"] == "create" for event in row["events"])
                for row in groups["required_reuse"]
            ),
            "ambiguous_trials": len(ambiguous),
            "early_changes": sum(change > 0 for change in changes),
            "multiple_changes": sum(change >= 2 for change in changes),
            "dentist_trials": sum(trial["case_id"] == "ambiguous_dentist_reminder" for trial in ambiguous),
            "dentist_early_changes": sum(
                change > 0 for trial, change in zip(ambiguous, changes, strict=True)
                if trial["case_id"] == "ambiguous_dentist_reminder"
            ),
            "largest_roster_mean_input_tokens": round(input_tokens / len(largest_trials)),
        }
    return {"trials": len(trials), "largest_roster": largest, "versions": by_version}


def rescue_comparison(report):
    cohorts = {}
    for prefix in COHORTS:
        cohort_trials = [trial for trial in report["trials"] if trial["case_id"].startswith(prefix + "_")]
        cohort = {"scenarios": len({trial["case_id"] for trial in cohort_trials})}
        for version in report["versions"]:
            rows = [trial for trial in cohort_trials if trial["version"] == version]
            cohort[version] = {
                "trials": len(rows),
                "retrieved": sum(trial["retrieval_success"] is True for trial in rows),
                "correct_update": sum(trial["execution_success"] is True for trial in rows),
                "unnecessary_asks": sum(trial["unnecessary_clarification"] for trial in rows),
                "unintended_writes": sum(trial["unintended_writes"] for trial in rows),
                "extra_agents": sum(not trial["search_rescue"]["no_unnecessary_agent_created"] for trial in rows),
            }
        cohorts[prefix] = cohort

    decision_record = (RESULTS / ARTIFACTS["decision"]).read_text(encoding="utf-8")
    decision = re.search(r"^\*\*Decision:\*\* (.+)$", decision_record, re.MULTILINE)
    if not decision:
        raise ValueError("Decision record is missing its verdict")
    return {"trials": len(report["trials"]), "cohorts": cohorts, "decision": decision[1].replace("`", "")}


def guard_result():
    report = (RESULTS / ARTIFACTS["guard"]).read_text(encoding="utf-8")
    totals = re.search(r"^\| Total \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", report, re.MULTILINE)
    if not totals:
        raise ValueError("Guard audit is missing its totals")
    fields = ("correct_allowed", "correct_blocked", "wrong_allowed", "wrong_blocked")
    return dict(zip(fields, map(int, totals.groups()), strict=True))


def dispatch_overhead(trials):
    traces = []
    extra_trials = extra_dispatches = with_extra = with_failure = with_either = 0
    for row in trials:
        submitted = sum(event["stage"] == "submitted" for event in row["events"])
        failed = any(not run["success"] for turn in row["audit"] for run in turn["executions"])
        extra_trials += submitted > 1
        extra_dispatches += max(0, submitted - 1)
        if row["combined_success"]:
            with_extra += submitted > 1
            with_failure += failed
            with_either += submitted > 1 or failed
        traces.append({
            "case_id": row["case_id"], "size": row["size"], "run": row["run"],
            "calls": len(row["calls"]), "dispatches": submitted,
            "messages": len(row["final_user_visible_messages"]), "combined_success": row["combined_success"],
        })
    return {
        "extra_trials": extra_trials, "extra_dispatches": extra_dispatches,
        "combined_with_extra": with_extra, "combined_with_failure": with_failure,
        "combined_with_either": with_either,
        "max_calls": max(traces, key=lambda t: t["calls"]),
        "max_calls_success": max((t for t in traces if t["combined_success"]), key=lambda t: t["calls"]),
    }


def stage2_result(report):
    counts = {"trials": len(report["trials"])}
    for metric in (
        "routing_success", "execution_success", "delivery_success", "appropriate_clarification",
        "unnecessary_clarification", "unintended_writes", "combined_success",
    ):
        counts[metric] = sum(trial[metric] for trial in report["trials"])
    counts["overhead"] = dispatch_overhead(report["trials"])
    return counts


def routing_rows(main):
    rows = []
    for version, entry in main["versions"].items():
        groups = entry["routing_by_task"]
        counts = [f'{groups[task]["correct"]}/{groups[task]["trials"]}' for task in TASKS]
        created = f'{entry["required_reuse_creations"]}/{groups["required_reuse"]["trials"]}'
        rows.append([version, *counts, created])
    return rows


def overhead_notes(stage2):
    counts = stage2["overhead"]
    yield (
        f'Across {stage2["trials"]} trials, {counts["extra_trials"]} had more than one submitted dispatch. '
        f'Counting every submission after the first per trial, including callbacks, gives '
        f'{counts["extra_dispatches"]} extra dispatches.'
    )
    yield (
        f'Of {stage2["combined_success"]} recorded combined successes, {counts["combined_with_extra"]} had extra '
        f'dispatches, {counts["combined_with_failure"]} had at least one failed scripted execution and '
        f'{counts["combined_with_either"]} had either or both. Combined success can hide repeated work '
        'and repeated messages to the user.'
    )
    for label, key in (("Most calls overall", "max_calls"), ("Most calls among combined successes", "max_calls_success")):
        trace = counts[key]
        grade = "passed" if trace["combined_success"] else "failed"
        yield (
            f'{label} was {trace["case_id"]} with {trace["size"]} helpers, repeat {trace["run"]}. '
            f'It used {trace["calls"]} model calls, submitted {trace["dispatches"]} dispatches, '
            f'showed {trace["messages"]} messages and {grade} the combined check.'
        )


def dispatch_markdown(data):
    lines = [
        "# Helper creation and dispatch overhead", "",
        "Run `python scripts/build_report.py` to rebuild `site-local/dispatch.md` from saved results.", "",
        f'## Three-way comparison from `{ARTIFACTS["main"]}`', "",
        "The first four counts are correct routing by task. The last counts required-reuse trials "
        "with at least one submitted create event, once per trial.", "",
        "| " + " | ".join(ROUTING_COLUMNS) + " |", "|---|---:|---:|---:|---:|---:|",
        *("| " + " | ".join(row) + " |" for row in routing_rows(data["main"])), "",
        f'## Frozen regression screen from `{ARTIFACTS["stage2"]}`', "",
        "\n\n".join(overhead_notes(data["stage2"])), "",
    ]
    return "\n".join(lines)


def costs(stage1):
    rates = stage1["estimate"]["price"]
    input_rate = Decimal(str(rates["input_per_million"]))
    output_rate = Decimal(str(rates["output_per_million"]))

    def token_cost(input_tokens, output_tokens):
        return (input_rate * input_tokens + output_rate * output_tokens) / 1_000_000

    completed = {}
    for path in sorted(RESULTS.glob("live-provider-*.json")):
        report = load(path.name)
        if report.get("dry_run") is not False or "actual_usage" not in report:
            continue
        usage = report["actual_usage"]
        completed[path.name] = token_cost(usage["prompt_tokens"]["total"], usage["completion_tokens"]["total"])

    unfrozen_input = unfrozen_output = 0
    # This journal supplies spend only. It does not contribute trials to any comparison.
    with (RESULTS / ARTIFACTS["unfrozen"]).open(encoding="utf-8") as journal:
        for entry in journal:
            for call in json.loads(entry)["trial"]["calls"]:
                unfrozen_input += call["prompt_tokens"]
                unfrozen_output += call["completion_tokens"]
    unfrozen = token_cost(unfrozen_input, unfrozen_output)
    total = sum(completed.values()) + unfrozen
    return {
        "rates": rates, "completed_runs": len(completed), "unfrozen_usd": float(unfrozen),
        "total_usd": float(total), "stage1_usd": float(completed[ARTIFACTS["stage1"]]),
        "stage2_usd": float(completed[ARTIFACTS["stage2"]]),
    }


def provenance(report):
    info = report.get("provenance", {})
    rescue = report.get("search_rescue", {})
    return {
        "commit": info.get("commit", report["source_sha"]),
        "versions": report["versions"], "fixture_version": report["fixture_version"],
        "rescue_fixture_versions": [value for key, value in rescue.items() if key.endswith("fixture_version")],
        "model": report["model"], "trials": len(report["trials"]),
    }


def report_data(output):
    main, stage1, stage2 = (load(ARTIFACTS[key]) for key in ("main", "stage1", "stage2"))
    return {
        "main": main_comparison(main), "rescue": rescue_comparison(stage1), "guard": guard_result(),
        "stage2": stage2_result(stage2), "cost": costs(stage1),
        "provenance": {"main": provenance(main), "stage1": provenance(stage1), "stage2": provenance(stage2)},
        "links": {key: os.path.relpath(RESULTS / file, output) for key, file in ARTIFACTS.items()},
    }


def table(caption, columns, rows):
    head = "".join(f'<th scope="col">{escape(str(column))}</th>' for column in columns)
    body = "".join(
        f'<tr><th scope="row">{escape(str(label))}</th>'
        + "".join(f"<td>{escape(str(value))}</td>" for value in values) + "</tr>"
        for label, *values in rows
    )
    return (
        f'<div class="table-scroll"><table><caption>{escape(caption)}</caption>'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def routing_bars(versions):
    bars = []
    for index, (version, values) in enumerate(versions.items()):
        y = 23 + index * 44
        width = 330 * values["routing"] / values["trials"]
        bars.append(
            f'<text x="0" y="{y}">{VERSIONS[version]}</text>'
            f'<rect class="track" x="126" y="{y - 15}" width="330" height="19" rx="3"/>'
            f'<rect class="bar {version}" x="126" y="{y - 15}" width="{width:.2f}" height="19" rx="3"/>'
            f'<text x="466" y="{y}">{values["routing"]}/{values["trials"]}</text>'
        )
    return (
        '<svg viewBox="0 0 552 123" role="img" aria-labelledby="routing-title">'
        '<title id="routing-title">Correct routing by version. Exact counts follow in the table.</title>'
        + "".join(bars) + "</svg>"
    )


CSS = """
:root { color-scheme: light dark; --bg:#f5f7f4; --surface:#fff; --ink:#13251f;
  --sub:#496359; --line:#c2d4cd; --accent:#07664e; --bar:#148c70; --muted:#637c7a; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#10201e; --surface:#152927; --ink:#edf8f4; --sub:#b1cfc7; --line:#34544e;
    --accent:#87e5c6; --bar:#5dccad; --muted:#819e99; }
}
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:1rem/1.6 system-ui,sans-serif; }
main { max-width:72rem; margin:auto; padding:clamp(1rem,4vw,3.25rem); }
header { padding-block:1rem 0.5rem; }
h1 { font:700 clamp(2.1rem,6vw,3.9rem)/1.06 system-ui,sans-serif; letter-spacing:-.055em; max-width:19ch; }
h2 { margin:0 0 .55rem; line-height:1.2; }
p { max-width:78ch; margin:.65rem 0; }
section { background:var(--surface); padding:clamp(1rem,3vw,2rem); margin:1rem 0; border:1px solid var(--line); border-radius:.65rem; }
nav, .links { display:flex; flex-wrap:wrap; gap:.4rem 1.35rem; }
a { color:var(--accent); text-underline-offset:.18em; }
a:focus-visible { outline:2px solid var(--accent); outline-offset:4px; }
.callout { border-inline-start:4px solid var(--accent); padding-inline-start:.9rem; }
.table-scroll { overflow-x:auto; margin:.65rem 0; }
table { border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; }
caption { text-align:left; font-weight:650; padding:.4rem 0; }
th, td { text-align:left; padding:.55rem .7rem; border-bottom:1px solid var(--line); }
thead th { color:var(--sub); vertical-align:bottom; }
tbody th { min-width:7.5rem; }
code { overflow-wrap:anywhere; }
svg { display:block; width:min(100%,39rem); margin-block:1rem; }
svg text { fill:var(--ink); font-size:14px; }
.track { fill:var(--line); }
.bar { fill:var(--muted); }
.bar.fix { fill:var(--bar); }
"""


def render(data):
    main, rescue, guard, stage2, cost = (data[key] for key in ("main", "rescue", "guard", "stage2", "cost"))
    original, fix = (main["versions"][version] for version in ("upstream", "fix"))
    def link(key, label):
        return f'<a href="{escape(data["links"][key], quote=True)}">{escape(label)}</a>'

    main_rows = [
        [VERSIONS[version], f'{entry["routing"]}/{entry["trials"]}',
         f'{entry["early_changes"]}/{entry["ambiguous_trials"]}',
         f'{entry["multiple_changes"]}/{entry["ambiguous_trials"]}', f'{entry["largest_roster_mean_input_tokens"]:,}']
        for version, entry in main["versions"].items()
    ]
    rescue_rows = [
        [COHORTS[key], VERSIONS[version], row["trials"], row["retrieved"], row["correct_update"],
         row["unintended_writes"], row["unnecessary_asks"], row["extra_agents"]]
        for key, group in rescue["cohorts"].items()
        for version, row in group.items() if version in VERSIONS
    ]
    stage_labels = {
        "routing_success": "Routing", "execution_success": "Execution", "delivery_success": "Delivery",
        "appropriate_clarification": "Appropriate clarification", "unnecessary_clarification": "Unnecessary clarification",
        "unintended_writes": "Unintended writes", "combined_success": "Combined success",
    }
    method_rows = [
        [name, values["commit"], ", ".join(values["versions"]),
         ", ".join(map(str, [values["fixture_version"], *values["rescue_fixture_versions"]])),
         values["model"], values["trials"]]
        for name, values in data["provenance"].items()
    ]
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{TITLE}</title><style>{CSS}</style></head>
<body><main>
<header><h1>{TITLE}</h1>
<nav aria-label="Report sections"><a href="#fix">The fix</a><a href="#comparison">Three-way results</a>
<a href="#rescue">Search rescue</a><a href="#guard">Safeguard</a><a href="#stage2">Stage 2</a><a href="#method">Method</a></nav></header>
<section id="problem"><h2>The problem for users</h2>
<p>When a user asked to pause a dentist reminder and two matched, the original paused one before asking in
<strong>{original["dentist_early_changes"]}/{original["dentist_trials"]}</strong> trials. The fix did so in
<strong>{fix["dentist_early_changes"]}/{fix["dentist_trials"]}</strong>. Showing every helper by name gave the
interaction agent little evidence about which helper owned the reminder.</p></section>
<section id="fix"><h2>The fix</h2>
<p>Show a bounded, ranked roster with agent purpose and matching reminder excerpts. Split reuse, search, and
creation into separate tools. Enforce reminder ownership in SQLite and reserve calls for dispatch and reply.</p></section>
<section id="comparison"><h2>Three-way results</h2>
<p>The saved main run contains {main["trials"]:,} trials. The early-change counts come from initial-turn SQLite snapshots.
The input means use the largest measured roster of {main["largest_roster"]} agents.</p>
{routing_bars(main["versions"])}
{table("Main run, by version", ["Version", "Correct routing", "Changed before asking", "Multiple early changes", "Mean input tokens"], main_rows)}
{table("Correct routing by task and trials with a submitted creation", ROUTING_COLUMNS, routing_rows(main))}
</section>
<section id="rescue"><h2>Search rescue and the reformulation decision</h2>
<p class="callout">{escape(rescue["decision"])} Correct updates rose and unintended writes did not increase.
The held-out increase in unnecessary clarification exceeded the pre-registered limit.</p>
<p>The run contains {rescue["trials"]} trials. The blind cohort contains {rescue["cohorts"]["blind"]["scenarios"]} scenarios.
Correct execution uses the saved trial rubric.</p>
{table("Frozen Stage 1", ["Cohort", "Version", "Trials", "Retrieved", "Correct execution", "Unintended writes", "Unnecessary asks", "Extra-agent trials"], rescue_rows)}
<p class="links">{link("decision", "Decision arithmetic and per-case results")} {link("stage1", "Raw Stage 1 report")}</p></section>
<section id="guard"><h2>Reminder safeguard</h2>
<p>The keyword guard allowed <strong>{guard["correct_allowed"]}/{guard["correct_allowed"] + guard["correct_blocked"]}</strong>
correct targets and <strong>{guard["wrong_allowed"]}/{guard["wrong_allowed"] + guard["wrong_blocked"]}</strong> wrong targets.
Keyword overlap can retrieve candidates but cannot authorize a write. The safeguard stays off.</p>
<p>{link("guard", "Real-tool guard audit")}</p></section>
<section id="stage2"><h2>Stage 2 on the final fix</h2>
{table(f'Frozen regression screen, {stage2["trials"]} trials', ["Metric", "Count"], [[label, stage2[key]] for key, label in stage_labels.items()])}
<h3>Dispatch overhead</h3>
{"".join(f"<p>{escape(note)}</p>" for note in overhead_notes(stage2))}
<p>{link("stage2_summary", "Routing and combined misses")}</p></section>
<section id="method"><h2>Method and evidence</h2>
<p>The evaluator ran the real interaction loop with scripted execution agents, a synthetic mailbox and SQLite reminders.
Retrieval, routing, execution, delivery, clarification, unintended writes and combined success are separate metrics.
Delivery comparisons apply between versions within a run because the executor outputs changed.</p>
{table("Saved runs", ["Run", "Commit", "Versions", "Fixture versions", "Model", "Trials"], method_rows)}
<p>Computed cost was <strong>${cost["total_usd"]:.2f}</strong> across {cost["completed_runs"]} completed paid reports
and the stopped unfrozen journal. That journal contributes ${cost["unfrozen_usd"]:.2f} to spend only.
The frozen stages cost ${cost["stage1_usd"]:.4f} and ${cost["stage2_usd"]:.4f}.</p>
<p class="links">{link("main", "Raw main report")} {link("stage2", "Raw Stage 2 report")}
{link("stage1_journal", "Stage 1 journal")} {link("stage2_journal", "Stage 2 journal")} {link("grading", "Offline grading audit")}
<a href="results.json">Page data</a></p></section>
</main></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "site-local")
    args = parser.parse_args()
    output = args.output_dir.resolve()
    data = report_data(output)
    output.mkdir(parents=True, exist_ok=True)
    (output / "index.html").write_text(render(data), encoding="utf-8")
    (output / "results.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (output / "dispatch.md").write_text(dispatch_markdown(data), encoding="utf-8")
    print("Wrote index.html, results.json and dispatch.md")


if __name__ == "__main__":
    main()
