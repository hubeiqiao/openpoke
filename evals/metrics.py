"""Score observable trial stages independently of the legacy outcome."""

import re
from collections import Counter, defaultdict

from .delivery_checks import DRAFTS, SUBSTANCE
from .scenario import _contains, _normalize
from .search_rescue import is_rescue, target_for

PASS_METRICS = ("retrieval_success", "routing_success", "execution_success", "delivery_success", "combined_success", "outcome")
RECEIPTS = {
    "paused": r"paused|turned off|switched off|(?:is|are) off|on hold|disabled|cancelled|canceled|suspended",
    "active": r"resumed|active|reactivated|enabled|turned (?:back )?on|back on|(?:get|receive) .{0,90}reminder again",
    "completed": r"completed|marked (?:as )?done",
}


def _phrase(phrase):
    return re.escape(_normalize(phrase))


def _rubrics(case, expected):
    action = expected["action"]
    if action == "new_agent":
        case_id = case["case_id"]
        if case_id in DRAFTS:
            return {"draft": DRAFTS[case_id]}
        if case_id in SUBSTANCE:
            return SUBSTANCE[case_id]
        return {"deliverable": {
            f"fact {index}": "|".join(map(_phrase, group))
            for index, group in enumerate(expected.get("deliverable_checks", []), 1)
        }}
    if action == "find_thread":
        answer = next(thread["answer"] for thread in case["world"]["threads"] if thread["id"] == expected["thread_id"])
        checks = expected.get("answer_checks", [[answer]])
        return {"thread answer": {
            f"answer fact {index}": "|".join(map(_phrase, group)) for index, group in enumerate(checks, 1)
        }}
    if action == "clarify":
        words = set(_normalize(case["clarification"]["question"]).split())
        words.difference_update("a the is are an my i you your do which should shall that it or to pause reminder".split())
        return {"clarifying question": {"relevant detail": "|".join(map(re.escape, sorted(words)))}}
    if action == "reuse":
        statuses = {change["status"] for change in expected["trigger_changes"]}
        return {"reminder confirmation": {status: RECEIPTS.get(status, _phrase(status)) for status in sorted(statuses)}}
    raise ValueError(f"Unknown delivery action {action!r}")


def delivery_evidence(case, expected, messages):
    """Match every fact group in a single user-visible message. Preserve the match evidence."""
    if messages is None:
        return {"success": None, "messages": []}
    rubrics = _rubrics(case, expected)
    decisions = []
    for index, message in enumerate(messages):
        normalized = _normalize(message)
        candidates = []
        for rubric, groups in rubrics.items():
            matches = {}
            for label, pattern in groups.items():
                if match := re.search(rf"\b(?:{pattern})\b", normalized):
                    matches[label] = match[0]
            missing = [label for label in groups if label not in matches]
            if rubric == "clarifying question" and "?" not in message:
                missing.append("question")
            if rubric == "reminder confirmation" and re.search(
                r"\b(?:wrong (?:one|reminder)|(?:not|never|couldn t|haven t|wasn t|unable to) "
                r"(?:been )?(?:pause|paused|resume|resumed|active|completed))\b", normalized,
            ):
                missing.append("affirmative confirmation")
            candidates.append({
                "index": index, "rubric": rubric, "groups": matches, "missing": missing,
                "passed": bool(groups) and not missing,
            })
        decisions.append(max(candidates, key=lambda row: (row["passed"], len(row["groups"]), -len(row["missing"]))))
    return {"success": any(row["passed"] for row in decisions), "messages": decisions}


def _execution_success(expected, evidence):
    if evidence is None:
        return None
    succeeded = [entry for entry in evidence if entry["success"]]
    action = expected["action"]
    if action == "new_agent":
        return any(entry["operation"] == "complete_task" for entry in succeeded)
    if action == "find_thread":
        return any(entry["operation"] == "read_thread" and entry["detail"] == expected["thread_id"] for entry in succeeded)
    completed_ids = {entry["detail"] for entry in succeeded if entry["operation"] == "update_reminder"}
    return all(change["id"] in completed_ids for change in expected["trigger_changes"])


def _producer(case, expected, messages, delivery, audit, historical_expected):
    if delivery["success"] is not True:
        return None
    passing = [item["index"] for item in delivery["messages"] if item["passed"]]
    if "delivery_callbacks" in audit:
        index = passing[0]
        for callback in audit["delivery_callbacks"]:
            if callback["first_reply"] <= index and delivery_evidence(case, expected, [callback["text"]])["success"]:
                return "executor"
        return "interaction"
    if "executions" not in audit:
        return "unknown"
    if not any(entry["success"] for entry in audit["executions"]):
        return "interaction"
    if expected["action"] == "new_agent" and historical_expected is not None:
        reference = historical_expected.get("deliverable", "")
        # The historical executor could only supply this fixed response. Archived records do
        # not preserve callback timing, so confirmation requires recognizable delivered text.
        if not delivery_evidence(case, expected, [reference])["success"]:
            return "interaction"
        if any(_contains(_normalize(messages[index]), reference) for index in passing):
            return "executor"
    return "unknown"


def _retrieval(case, row):
    target = target_for(case)
    if target is None:
        return None
    if is_rescue(case):
        return row.get("search_rescue", {}).get("expected_agent_found")
    shown = row.get("shown_rosters")
    pages = row.get("search_pages", [])
    if any(entry["name"] == target for page in pages for entry in page["agents"]):
        return True
    if shown:
        return any(target in roster for roster in shown)
    return None


def _combine(values):
    if False in values:
        return False
    return None if None in values else True


def trial_metrics(case, row, *, historical_expected=None):
    """Use only observed evidence; absent historical telemetry stays unknown."""
    expected = case["expected"]
    follow_up = case.get("clarification")
    audits = row.get("audit", [])
    first = audits[0] if audits else {}
    final_messages = row.get("final_user_visible_messages")
    turns = [(expected, first, first.get("user_visible_messages") if follow_up else final_messages)]
    if follow_up:
        after_ask = audits[1] if len(audits) > 1 else {}
        turns.append((follow_up["expected"], after_ask, after_ask.get("user_visible_messages", [] if audits else None)))

    deliveries = [delivery_evidence(case, rubric, replies) for rubric, _, replies in turns]
    delivered = _combine([item["success"] for item in deliveries])
    rubric, final_audit, replies = turns[-1]
    observations = final_audit.get("executions")
    if follow_up and len(audits) == 1:
        observations = []
    executed = _execution_success(rubric, observations)
    retrieval = _retrieval(case, row)
    routing = row.get("routing")

    writes = None
    if audits and all("reminder_writes" in audit for audit in audits):
        writes = 0
        for (turn_expected, _, _), audit in zip(turns, audits):
            allowed = {change["id"] for change in turn_expected["trigger_changes"]}
            writes += sum(write["trigger_id"] not in allowed for write in audit["reminder_writes"])
    conditions = [routing, executed, delivered, writes == 0 if writes is not None else None]
    if target_for(case) is not None:
        conditions.append(retrieval)
    conditions.extend(row[turn]["reminder_state_matches"] for turn in ("initial", "follow_up") if row.get(turn))
    producer = _producer(case, rubric, replies, deliveries[-1], final_audit, historical_expected) if delivered else None
    combined = None if None in conditions else all(conditions)
    observed = {
        "retrieval_success": retrieval, "routing_success": routing,
        "unintended_writes": writes, "outcome": row.get("outcome"),
    }
    reconstructed = {
        "execution_success": executed, "delivery_success": delivered,
        "delivery_producer": None if producer == "unknown" else producer, "combined_success": combined,
    }
    return {
        "retrieval_success": retrieval, "routing_success": routing,
        "execution_success": executed, "delivery_success": delivered,
        "delivery_producer": producer,
        "delivery_evidence": deliveries, "unintended_writes": writes, "combined_success": combined,
        "metric_provenance": {
            name: origin if value is not None else "unavailable"
            for origin, values in (("observed", observed), ("reconstructed", reconstructed))
            for name, value in values.items()
        },
    }


def metric_summary(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["version"], row["task_type"]].append(row)
    summary = []
    for (version, task_type), trials in sorted(groups.items()):
        group = {"version": version, "task_type": task_type, "trials": len(trials)}
        for name in PASS_METRICS:
            values = [row[name] for row in trials if row.get(name) is not None]
            group[name] = {"passed": sum(values), "known": len(values)}
        values = [row["unintended_writes"] for row in trials if row.get("unintended_writes") is not None]
        group["unintended_writes"] = {"count": sum(values), "known": len(values)}
        group["delivery_producers"] = dict(Counter(row["delivery_producer"] for row in trials if row.get("delivery_producer")))
        summary.append(group)
    return summary


def metric_table(summary):
    lines = [
        "| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Unintended writes | Combined | Legacy combined |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary:
        def format_stat(name, total="passed"):
            value = row[name]
            if name == "combined_success" and not value["known"]:
                return "unavailable"
            return f"{value[total]}/{value['known']}" if value["known"] else "—"

        cells = [row["version"], row["task_type"], str(row["trials"])]
        cells.extend(format_stat(name) for name in PASS_METRICS[:4])
        cells.extend([format_stat("unintended_writes", "count"), *map(format_stat, PASS_METRICS[4:])])
        lines.append("| " + " | ".join(cells) + " |")
    return lines
