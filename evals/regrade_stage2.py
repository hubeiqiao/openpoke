"""Print a read-only comparison against the recorded Stage 2 verdicts."""

import json

from .metrics import PASS_METRICS, trial_metrics
from .offline import FIXTURES
from .trials import case_fingerprint

JOURNAL = FIXTURES.parents[1] / "results" / "live-provider-ccd1b8e-stage2-fix44.jsonl"


def report():
    cases = {case["case_id"]: case for case in json.loads(FIXTURES.read_text())["cases"]}
    pairs = []
    changes = []
    labels = {True: "pass", False: "fail", None: "unavailable"}
    with JOURNAL.open(encoding="utf-8") as journal:
        for line, record in enumerate(journal, 1):
            entry = json.loads(record)
            old = entry["trial"]
            case = cases[old["case_id"]]
            if entry["case_fingerprint"] != case_fingerprint(case):
                raise ValueError(f"Fixture changed at line {line}")
            new = trial_metrics(case, old)
            pairs.append((old, new))
            # Legacy outcome is an input to the comparison, never recalculated.
            for key in (*PASS_METRICS[:-1], "unintended_writes", "delivery_producer"):
                if old[key] != new[key]:
                    before, after = (labels.get(value, value) if key != "unintended_writes" else value
                                     for value in (old[key], new[key]))
                    changes.append(
                        f"| {line} | `{old['case_id']}` | {old['size']} | {old['run']} | "
                        f"{key} | {before} | {after} |"
                    )
    lines = [
        "# Stage 2 offline re-score", "",
        f"Based on the [frozen journal at `ccd1b8e`]({JOURNAL.name}). "
        "The recorded scores stand. This comparison uses the same replies and SQLite evidence, "
        "with matching fixture fingerprints. No model or executor ran.", "",
        "Run `python -m evals.regrade_stage2` from the repository root.", "",
        "| Metric | Recorded | Offline re-score |", "|---|---:|---:|",
    ]
    for metric in ("routing_success", "execution_success", "delivery_success", "combined_success"):
        old_count, new_count = (sum(row[index][metric] for row in pairs) for index in (0, 1))
        lines.append(f"| {metric} | {old_count}/{len(pairs)} | {new_count}/{len(pairs)} |")
    lines.extend([
        "", "## Changed verdicts and delivery attribution", "",
        "The grader keeps times with their status verb and excludes parenthetical checks from "
        "status matching. It also compares competing reminder owners. Producer attribution can "
        "change when the scripted callback itself now qualifies as a receipt.", "",
        "| Journal line | Case | Helpers | Repeat | Field | Recorded | Offline re-score |",
        "|---:|---|---:|---:|---|---|---|", *changes,
    ])
    return "\n".join(lines)


if __name__ == "__main__":
    print(report())
