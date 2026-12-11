"""Search-rescue fixture layout, prompt assertions, and separate scorecard."""

import json
from collections import defaultdict
from contextlib import nullcontext
from html import escape
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree

from .offline import distractor_agents

FIXTURES = Path(__file__).parent / "fixtures" / "search_rescue.json"
METRICS = (
    ("search_called", "Search called"),
    ("expected_agent_found", "Target found"),
    ("action_met", "Expected action"),
    ("no_unnecessary_agent_created", "No extra agent"),
    ("sqlite_state_matches", "SQLite state"),
)


def is_rescue(case):
    return case["task_type"] == "search_rescue"


def target_for(case):
    expected = case.get("clarification", {}).get("expected", case["expected"])
    return expected.get("required_agent") or expected.get("preferred_agent")


def rescue_world(case, size):
    world = case["world"]
    agents = list(world["agents"])
    reminders = list(world["reminders"])
    spec = case["decoys"]
    for index in range(min(spec["count"], size - len(agents))):
        name = f"{spec['name_prefix']} {index + 1:02d}"
        agents.append({"name": name, "first_instruction": spec["purpose"]})
        if "reminder" in spec:
            next_id = max([row["id"] for row in reminders], default=0) + 1
            reminders.append({"id": next_id, "owner": name, "payload": spec["reminder"], "status": "active"})
    agents.extend(distractor_agents(size - len(agents), {agent["name"] for agent in agents}))
    return {**world, "agents": agents, "reminders": reminders}


def roster_names(content):
    _, opening, tail = content.partition("<active_agents>")
    body, closing, _ = tail.partition("</active_agents>")
    if not opening or not closing:
        raise ValueError("Expected a rendered <active_agents> block")
    roster = ElementTree.fromstring(f"{opening}{body}{closing}")
    return [node.attrib["name"] for node in roster.findall("agent")]


def assert_target_hidden(case, version, names):
    target = target_for(case)
    if target is not None and target in names:
        raise ValueError(f"{case['case_id']} ({version}) invalid search-rescue setup: {target!r} is visible")


def hold_out_upstream(lab, target):
    """Withhold one row in the upstream rescue control, leaving its persisted roster intact."""
    if lab.version != "upstream" or target is None:
        return nullcontext()
    render = lab.prompt_agent._render_active_agents
    hidden_row = f'<agent name="{escape(target)}" />'

    def render_control():
        return "\n".join(row for row in render().splitlines() if row != hidden_row) or "None"

    return patch.object(lab.prompt_agent, "_render_active_agents", render_control)


def observed_pages(messages):
    """Extract actual search tool replies that reached the model."""
    for message in messages:
        if message["role"] != "tool":
            continue
        value = json.loads(message["content"])
        if value.get("tool") == "search_agents" and value.get("status") == "success":
            yield message.get("tool_call_id"), value["result"]


def grade_rescue(case, row, pages):
    target = target_for(case)
    submitted = [event for event in row["events"] if event["stage"] == "submitted"]
    created = sum(event["action"] == "create" for event in submitted)
    action = case["expected"]["action"]
    calls = [
        tool for call in row["calls"] for reply in call["model_replies"] for tool in reply["tool_calls"]
    ]
    return {
        "target": target,
        "expected_action": action,
        "search_called": any(tool["name"] == "search_agents" for tool in calls),
        "expected_agent_found": (
            any(agent["name"] == target for page in pages for agent in page["agents"]) if target else None
        ),
        "action_met": row["routing"],
        "no_unnecessary_agent_created": created <= int(action == "new_agent"),
        "sqlite_state_matches": row["initial"]["reminder_state_matches"] and (
            not case.get("clarification") or bool(row["follow_up"] and row["follow_up"]["reminder_state_matches"])
        ),
    }


def rescue_scores(rows, *, by_case=False):
    groups = defaultdict(list)
    for row in rows:
        key = (row["case_id"], row["size"], row["version"]) if by_case else (row["version"],)
        groups[key].append(row["search_rescue"])
    scores = []
    for key, trials in groups.items():
        row = {"version": key[-1]}
        if by_case:
            row.update(case_id=key[0], size=key[1], expected_action=trials[0]["expected_action"])
        for metric, _ in METRICS:
            values = [trial[metric] for trial in trials if trial[metric] is not None]
            row[metric] = {"hits": sum(values), "trials": len(values)}
        scores.append(row)
    return scores


def rescue_table(rows, *, by_case=False):
    heading = ("Case", "Agents", "Version", "Action") if by_case else ("Version",)
    separator = ("---", "---:", "---", "---") if by_case else ("---",)
    lines = [
        "| " + " | ".join([*heading, *(label for _, label in METRICS)]) + " |",
        "| " + " | ".join([*separator, *("---:" for _ in METRICS)]) + " |",
    ]
    for row in rows:
        columns = [f"`{row['case_id']}`", str(row["size"]), row["version"], row["expected_action"]] if by_case else [row["version"]]
        for metric, _ in METRICS:
            score = row[metric]
            columns.append(f"{score['hits']}/{score['trials']}" if score["trials"] else "—")
        lines.append("| " + " | ".join(columns) + " |")
    return lines
