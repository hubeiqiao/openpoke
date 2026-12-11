"""Regrade only the evidence retained in the first provider pilot."""

from collections import Counter

from .live import Price
from .scenario import first_dispatch_matches


def regrade_saved(report: dict, cases: list[dict], price: Price) -> dict:
    by_id = {case["case_id"]: case for case in cases}
    rows = []
    calls = []
    for trial in report["trials"]:
        calls.extend(trial["calls"])
        case = by_id[trial["case_id"]]
        expected = case["expected"]
        action = expected["action"]
        submitted = [event for event in trial["events"] if event["stage"] == "submitted"]
        outcome = trial["outcome"]
        outcome_status = "saved verdict retained"
        if action == "clarify":
            first_count = trial["initial"]["submitted"]
            first_ok = trial["initial"]["routing"] and first_count == 0
            follow = submitted[first_count:]
            routing = bool(first_ok and trial["follow_up"] and first_dispatch_matches(
                case["clarification"]["expected"], follow
            ))
            extra = first_count + max(0, len(follow) - bool(trial["follow_up"]))
        else:
            routing = first_dispatch_matches(expected, submitted)
            extra = max(0, len(submitted) - 1)
            if action in {"find_thread", "new_agent"}:
                if submitted:
                    # Acceptance and execution completion do not prove that the right operation worked.
                    outcome, outcome_status = None, "rerun required for corrected outcome"
                else:
                    outcome, outcome_status = False, "no execution in saved trial"

        rows.append({
            "case_id": trial["case_id"], "version": trial["version"], "size": trial["size"],
            "run": trial["run"], "first_dispatch": submitted[0] if submitted else None,
            "submitted": len(submitted), "extra_dispatches": extra,
            "saved_routing": trial["routing"], "regraded_routing": routing,
            "saved_outcome": trial["outcome"], "outcome": outcome, "outcome_status": outcome_status,
            "saved_question_flag": trial["unnecessary_question"],
        })
    usage = {
        "calls": len(calls),
        "prompt_tokens": sum(call["prompt_tokens"] for call in calls),
        "completion_tokens": sum(call["completion_tokens"] for call in calls),
        "billed_cost": sum(call.get("billed_cost", call.get("cost")) or 0 for call in calls),
        "billed_calls_reported": sum(call.get("billed_cost", call.get("cost")) is not None for call in calls),
    }
    usage["computed_cost"] = price.cost(usage["prompt_tokens"], usage["completion_tokens"])
    return {
        "source_sha": report["source_sha"], "fixture_version": report["fixture_version"],
        "usage": usage, "trials": rows,
    }


def audit_markdown(audit: dict) -> str:
    lines = [
        "# First Haiku pilot regrade",
        "",
        "First accepted dispatch determines routing. Extra dispatches are counted separately. "
        "The saved artifact contains dispatch events, turn judgments and token counts. "
        "It contains no model reply text, tool arguments, mailbox observations or SQLite snapshots.",
        "",
        "| Version | Saved routing | Regraded routing | Corrected outcomes requiring rerun |",
        "|---|---:|---:|---:|",
    ]
    for version in dict.fromkeys(row["version"] for row in audit["trials"]):
        rows = [row for row in audit["trials"] if row["version"] == version]
        old = sum(row["saved_routing"] for row in rows)
        new = sum(row["regraded_routing"] for row in rows)
        pending = sum(row["outcome"] is None for row in rows)
        lines.append(f"| {version} | {old}/{len(rows)} | {new}/{len(rows)} | {pending} |")
    usage = audit["usage"]
    lines.extend([
        "",
        f"Provider-reported cost was ${usage['billed_cost']:.6f} across {usage['billed_calls_reported']} calls. "
        f"Recorded tokens at the supplied rates compute to ${usage['computed_cost']:.6f}.",
        "",
        "## Cases requiring an outcome rerun",
        "",
    ])
    counts = Counter(row["case_id"] for row in audit["trials"] if row["outcome"] is None)
    lines.extend(f"- `{case}` · {count} saved trials lack the evidence required to regrade." for case, count in counts.items())
    lines.extend([
        "",
        "The six bike trials had no accepted dispatch and failed the create-and-complete rubric. "
        "The original replies are unavailable, including whether they contained questions or draft text. "
        "Rerun the clarified fixture to evaluate completion.",
        "",
        "## Trial-level decisions",
        "",
        "| Case | Version | Agents | First accepted dispatch | Extra | Routing old → regraded | Outcome |",
        "|---|---|---:|---|---:|---|---|",
    ])
    for row in audit["trials"]:
        first = row["first_dispatch"]
        dispatch = f"{first['action']} · {first['agent_name']}" if first else "—"
        routing = f"{'pass' if row['saved_routing'] else 'fail'} → {'pass' if row['regraded_routing'] else 'fail'}"
        outcome = "Unknown" if row["outcome"] is None else ("Pass" if row["outcome"] else "Fail")
        lines.append(
            f"| `{row['case_id']}` | {row['version']} | {row['size']} | {dispatch} | "
            f"{row['extra_dispatches']} | {routing} | {outcome} · {row['outcome_status']} |"
        )
    return "\n".join(lines) + "\n"
