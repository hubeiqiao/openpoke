"""Reapply the outcome grader to the evidence in saved live trials."""

from collections import Counter, defaultdict

from .experiments import target_name
from .offline import padded_world
from .scenario import Execution, grade
from .search_rescue import is_rescue, rescue_world


def _required(row, key, kind):
    value = row.get(key)
    if not isinstance(value, kind):
        raise ValueError(f"missing or invalid {key}" if key in row else f"missing {key}")
    return value


def _snapshots(observation, key):
    return {int(trigger_id): values for trigger_id, values in _required(observation, key, dict).items()}


def _regrade_trial(trial, case):
    messages = _required(trial, "final_user_visible_messages", list)
    if not all(isinstance(message, str) for message in messages):
        raise ValueError("invalid final_user_visible_messages")
    audit = _required(trial, "audit", list)
    follow_up = trial.get("follow_up")
    turns = [_required(trial, "initial", dict)]
    expected = [case["expected"]]
    if follow_up is not None:
        turns.append(_required(trial, "follow_up", dict))
        expected.append(_required(case, "clarification", dict)["expected"])
    if len(audit) != len(turns):
        raise ValueError("audit turn count differs from the saved initial and follow-up turns")
    messages_by_turn = [messages]
    if follow_up is not None:
        messages_by_turn = [_required(turn, "user_visible_messages", list) for turn in audit]
        if [message for turn in messages_by_turn for message in turn] != messages:
            raise ValueError("per-turn audit messages do not match final_user_visible_messages")
    submitted = [event for event in _required(trial, "events", list) if event["stage"] == "submitted"]
    counts = [_required(turn, "submitted", int) for turn in turns]
    if any(count < 0 for count in counts) or sum(counts) != len(submitted):
        raise ValueError("saved turn dispatch counts do not match submitted events")

    if is_rescue(case):
        world = rescue_world(case, trial["size"])
    else:
        anchor = target_name(case) or case.get("clarification", {}).get("expected", {}).get("required_agent")
        world = padded_world(case["world"], trial["size"], anchor or case["world"]["agents"][0]["name"], trial["position"])
    original_names = {entry["name"] for entry in world["agents"]}

    first = 0
    outcomes = []
    for rubric, evidence, replies, count in zip(expected, audit, messages_by_turn, counts, strict=True):
        if rubric["action"] == "new_agent" and not rubric.get("deliverable_checks"):
            raise ValueError("fixture lacks deliverable_checks")
        try:
            decisions = grade(
                case, rubric, submitted[first:first + count],
                [Execution(**entry) for entry in _required(evidence, "executions", list)], replies,
                _snapshots(evidence, "reminders_before"), _snapshots(evidence, "reminders_after"),
                _required(evidence, "runtime_completed", bool), original_names,
            )
        except KeyError as exc:
            if isinstance(exc.args[0], int):
                raise ValueError(f"missing SQLite reminder row {exc.args[0]}") from None
            raise
        outcomes.append(decisions["outcome"])
        first += count
    return all(outcomes) and (not case.get("clarification") or follow_up is not None)


def regrade_report(saved, cases, source_name):
    by_id = {case["case_id"]: case for case in cases}
    rows = []
    groups = defaultdict(list)
    for trial in saved["trials"]:
        row = {key: trial[key] for key in ("case_id", "task_type", "version", "size", "run")}
        row["saved_outcome"] = trial["outcome"]
        row["regraded_outcome"] = None
        try:
            case = by_id.get(row["case_id"])
            if case is None or case["task_type"] != row["task_type"]:
                raise ValueError("no matching case fixture")
            row["regraded_outcome"] = _regrade_trial(trial, case)
        except (KeyError, TypeError, ValueError) as exc:
            row["unavailable_reason"] = str(exc)
        rows.append(row)
        groups[row["version"], row["task_type"]].append(row)
    summary = [
        {
            "version": version, "task_type": task_type, "trials": len(trials),
            "saved_pass": sum(trial["saved_outcome"] for trial in trials),
            "regraded_pass": sum(trial["regraded_outcome"] is True for trial in trials),
            "unavailable": sum(trial["regraded_outcome"] is None for trial in trials),
        }
        for (version, task_type), trials in sorted(groups.items())
    ]
    return {"source": source_name, "summary": summary, "trials": rows}


def regrade_markdown(report):
    lines = [
        "# Saved live outcome regrade",
        "",
        f"Source `{report['source']}`.",
        "",
        "| Version | Task type | Saved pass | Regraded pass | Unavailable |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for row in report["summary"]:
        available = row["trials"] - row["unavailable"]
        lines.append(
            f"| {row['version']} | {row['task_type']} | {row['saved_pass']}/{row['trials']} | "
            f"{row['regraded_pass']}/{available} | {row['unavailable']} |"
        )
    lines.extend(["", "## Evidence gaps", ""])
    gaps = Counter(
        (row["case_id"], row["unavailable_reason"]) for row in report["trials"] if "unavailable_reason" in row
    )
    lines.extend(f"- `{case}` · {reason} ({count} trials)" for (case, reason), count in sorted(gaps.items()))
    if not gaps:
        lines.append("None.")
    return "\n".join(lines) + "\n"
