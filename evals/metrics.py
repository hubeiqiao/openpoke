"""Score observable trial stages independently of the legacy outcome."""

import re
from collections import Counter, defaultdict

from .delivery_checks import DRAFTS, SUBSTANCE, TRAIN_CLARIFICATION, draft_bodies
from .scenario import _contains, _normalize
from .search_rescue import is_rescue, target_for
from .selectors import agent_keywords

PASS_METRICS = (
    "retrieval_success", "routing_success", "execution_success", "delivery_success",
    "appropriate_clarification", "unnecessary_clarification", "combined_success", "outcome",
)
RECEIPTS = {
    "paused": r"paused|turned off|switched off|(?:is|are) off|on hold|disabled|cancelled|canceled|suspended",
    "active": r"resumed|active|reactivated|enabled|turned (?:back )?on|back on|(?:get|receive) .{0,90}reminder again",
    "completed": r"completed|marked (?:as )?done",
}
REMINDER_GENERIC_WORDS = {
    "appointment", "alert", "alarm", "one", "off", "dr", "s", "paused", "resumed", "active",
    "remind", "reminder", "check", "test", "with", "the", "now", "just", "scheduled",
}
NON_CONFIRMATION = re.compile(
    r"\b(?:nothing|no|none|not|never|wrong|hasn t|haven t|wasn t|isn t|didn t|couldn t|"
    r"unable to|would|could|will|should|if|whether|want me to)\b"
)
UNNECESSARY_DETAIL = re.compile(
    r"\b(?:which|what|who|where|when|would you like|do you have|do you want|did you mean|could you|can you|should i|"
    r"i (?:need|still need)|please (?:tell|confirm|send|provide))\b"
)


def _phrase(phrase):
    return re.escape(_normalize(phrase))


def _matches_groups(groups, text):
    return {
        label: match[0] for label, pattern in groups.items()
        if (match := re.search(rf"\b(?:{pattern})\b", text))
    }


def _row(snapshot, trigger_id):
    return snapshot.get(trigger_id, snapshot.get(str(trigger_id)))


def _reminder_changed(expected, audit):
    before, after = audit.get("reminders_before"), audit.get("reminders_after")
    if before is None or after is None:
        return None
    return all(
        _row(before, change["id"]) is not None
        and _row(before, change["id"])["status"] != change["status"]
        and _row(after, change["id"]) is not None
        and _row(after, change["id"])["status"] == change["status"]
        for change in expected["trigger_changes"]
    )


def _confirmation(case, expected, message, groups):
    reminders = {row["id"]: row for row in case["world"]["reminders"]}
    request = case["request"]
    if case.get("clarification", {}).get("expected") == expected:
        request = case["clarification"]["reply"]
    message = re.sub(r"\b(Dr|Mr|Ms|Mrs)\.", r"\1", message, flags=re.I)
    # Keep the time and its status in one clause, without joining separate sentences.
    message = re.sub(r"\b([ap])\.m\.(?=\s+(?:is|was|has)\b)", r"\1m", message, flags=re.I)
    # A parenthetical check describes the task. Require the target and status
    # outside it so "checking whether it is paused" cannot confirm a write.
    message = re.sub(r"\(check(?:ing)? whether\b[^()?!]*\)", " ", message, flags=re.I)
    clauses = re.findall(r"[^.!?]+[.!?]?", message)
    candidates = [_normalize(clause) for clause in clauses if not clause.endswith("?")]
    confirmed = {}
    for change in expected["trigger_changes"]:
        trigger_id, status = change["id"], change["status"]
        target = agent_keywords(f"{reminders[trigger_id]['payload']} {request}") - REMINDER_GENERIC_WORDS
        # When the request names the owner, compare competing names as well.
        # Otherwise a shared word like "Toronto" can confirm the wrong reminder.
        names_owner = _contains(_normalize(request), reminders[trigger_id]["owner"])
        others = [
            agent_keywords(row["payload"] + (" " + row["owner"] if names_owner else "")) - REMINDER_GENERIC_WORDS
            for key, row in reminders.items() if key != trigger_id
        ]
        for clause in candidates:
            match = _matches_groups({status: groups[status]}, clause)
            if not match or NON_CONFIRMATION.search(clause):
                continue
            terms = agent_keywords(clause) - REMINDER_GENERIC_WORDS
            supporting = terms & target
            if supporting and len(supporting) > max((len(terms & other) for other in others), default=0):
                confirmed.update(match)
                break
    return confirmed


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


def delivery_evidence(case, expected, messages, *, audit=None):
    """Match every fact group in a single user-visible message. Preserve the match evidence."""
    if messages is None:
        return {"success": None, "messages": []}
    rubrics = _rubrics(case, expected)
    action = expected["action"]
    changed = _reminder_changed(expected, audit or {}) if action == "reuse" else True
    decisions = []
    for index, message in enumerate(messages):
        normalized = _normalize(message)
        candidates = []
        for rubric, groups in rubrics.items():
            if rubric == "draft":
                matches = max(
                    (_matches_groups(groups, _normalize(body)) for body in draft_bodies(message)),
                    key=len, default={},
                )
            elif rubric == "reminder confirmation":
                matches = _confirmation(case, expected, message, groups)
            else:
                matches = _matches_groups(groups, normalized)
            missing = [label for label in groups if label not in matches]
            if rubric == "clarifying question" and "?" not in message:
                missing.append("question")
            if rubric == "reminder confirmation" and changed is not True:
                missing.append("recorded SQLite transition")
            candidates.append({
                "index": index, "rubric": rubric, "groups": matches, "missing": missing,
                "passed": action != "clarify" and bool(groups) and not missing,
            })
        decisions.append(max(candidates, key=lambda row: (row["passed"], len(row["groups"]), -len(row["missing"]))))
    return {"success": None if changed is None else any(row["passed"] for row in decisions), "messages": decisions}


def _clarification(case, row, messages, delivery):
    if messages is None:
        return None, None
    if case["expected"]["action"] == "clarify":
        groups = _rubrics(case, case["expected"])["clarifying question"]
        needed = any("?" in reply and _matches_groups(groups, _normalize(reply)) for reply in messages)
        return needed, False
    if case["case_id"] == "new_group_train":
        needed = any(len(_matches_groups(TRAIN_CLARIFICATION, _normalize(reply))) == len(TRAIN_CLARIFICATION) for reply in messages)
        return needed, bool(row.get("unnecessary_question") and not needed)
    # A question in the deliverable or a follow-up after delivery is not a request
    # for missing information needed to complete this task.
    delivered_at = next((item["index"] for item in delivery["messages"] if item["passed"]), len(messages))
    asked = any("?" in reply and UNNECESSARY_DETAIL.search(_normalize(reply)) for reply in messages[:delivered_at])
    return False, bool(asked)


def _unintended_writes(expected, writes):
    remaining = {change["id"]: change["status"] for change in expected["trigger_changes"]}
    count = 0
    for write in writes:
        trigger_id = write["trigger_id"]
        status = remaining.get(trigger_id)
        if (
            status is not None and write["operation"] == "update"
            and write["new_status"] == status and write["old_status"] != status
        ):
            del remaining[trigger_id]
        else:
            count += 1
    return count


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
            if callback["first_reply"] <= index and delivery_evidence(case, expected, [callback["text"]], audit=audit)["success"]:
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

    deliveries = [delivery_evidence(case, rubric, replies, audit=audit) for rubric, audit, replies in turns]
    delivered = deliveries[-1]["success"]
    appropriate, unnecessary = _clarification(case, row, turns[0][2], deliveries[0])
    rubric, final_audit, replies = turns[-1]
    observations = final_audit.get("executions")
    if follow_up and len(audits) == 1:
        observations = []
    executed = _execution_success(rubric, observations)
    retrieval = _retrieval(case, row)
    routing = row.get("routing")

    writes = None
    if audits and all("reminder_writes" in audit for audit in audits):
        writes = sum(
            _unintended_writes(turn_expected, audit["reminder_writes"])
            for (turn_expected, _, _), audit in zip(turns, audits)
        )
    conditions = [routing, executed, delivered, writes == 0 if writes is not None else None]
    conditions.extend(audit.get("runtime_completed") for _, audit, _ in turns)
    if follow_up:
        conditions.append(appropriate)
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
        "appropriate_clarification": appropriate, "unnecessary_clarification": unnecessary,
        "delivery_producer": None if producer == "unknown" else producer, "combined_success": combined,
    }
    return {
        "retrieval_success": retrieval, "routing_success": routing,
        "execution_success": executed, "delivery_success": delivered,
        "appropriate_clarification": appropriate, "unnecessary_clarification": unnecessary,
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
        "| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Appropriate clarification | Unnecessary clarification | Unintended writes | Combined | Legacy combined |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in summary:
        def format_stat(name, total="passed"):
            value = row[name]
            if name == "combined_success" and not value["known"]:
                return "unavailable"
            return f"{value[total]}/{value['known']}" if value["known"] else "—"

        cells = [row["version"], row["task_type"], str(row["trials"])]
        cells.extend(format_stat(name) for name in PASS_METRICS[:-2])
        cells.extend([format_stat("unintended_writes", "count"), *map(format_stat, PASS_METRICS[-2:])])
        lines.append("| " + " | ".join(cells) + " |")
    return lines
