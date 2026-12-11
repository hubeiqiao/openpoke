"""Scripted model, owner-scoped executor and independent trial grading."""

import json
import re
from dataclasses import dataclass, field
from types import SimpleNamespace

EXECUTION_PROTOCOL = """
Evaluation executor: delegate with instructions as a JSON object. Available operations:
- {"operation":"update_reminder","reminder":"distinctive reminder text","status":"paused"}.
  Use status active to resume. The agent can edit only its own reminders.
- {"operation":"read_thread","subject":"distinctive email subject words"}.
  The mailbox is shared and matches distinct subject words or the full subject.
- {"operation":"complete_task","task":"the user's exact request"}.
  Use this for a new task. The executor returns a simulated deliverable.
If asking a clarification, ask in plain language and finish that turn without dispatching.
When relaying a mailbox answer or deliverable, include the executor's wording in your reply.
""".strip()


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def _matches(query: str, text: str) -> bool:
    terms = _normalize(query).split()
    return bool(terms) and set(terms) <= set(_normalize(text).split())


@dataclass
class Execution:
    agent: str
    operation: str
    success: bool
    detail: str | int | None = None


@dataclass
class ScriptedExecutor:
    lab: object
    case: dict
    observations: list[Execution] = field(default_factory=list)

    def bind(self, *, agent_name: str):
        async def execute(instructions: str):
            return self.execute(agent_name, instructions)
        return SimpleNamespace(execute=execute)

    def execute(self, agent: str, instructions: str):
        try:
            command = json.loads(instructions)
            if not isinstance(command, dict):
                command = {}
        except (ValueError, TypeError):
            command = {}
        operation = command.get("operation", "unknown")
        if operation == "update_reminder":
            phrase = command.get("reminder")
            status = command.get("status")
            records = self.lab.triggers.list_triggers(agent_name=agent)
            matches = [row for row in records if isinstance(phrase, str) and _matches(phrase, row.payload)]
            if len(matches) == 1 and status in ("active", "paused"):
                updated = self.lab.triggers.update_trigger(matches[0].id, agent_name=agent, status=status)
                if updated is not None:
                    return self._result(agent, operation, True, f"{updated.payload} is {updated.status}.", updated.id)
            return self._result(agent, operation, False, "No unique owned reminder matches that request.")
        if operation == "read_thread":
            query = command.get("subject")
            threads = self.case["world"].get("threads", [])
            matches = [
                thread for thread in threads
                if isinstance(query, str) and (query == thread["id"] or _matches(query, thread["subject"]))
            ]
            if len(matches) == 1:
                thread = matches[0]
                return self._result(agent, operation, True, thread["answer"], thread["id"])
            return self._result(agent, operation, False, "No unique email thread matches that request.")
        if operation == "complete_task":
            task = command.get("task")
            deliverable = self.case["expected"].get("deliverable")
            if deliverable and isinstance(task, str) and _normalize(task) == _normalize(self.case["request"]):
                return self._result(agent, operation, True, deliverable)
        return self._result(agent, str(operation), False, "The simulated executor could not complete that request.")

    def _result(self, agent, operation, success, text, detail=None):
        self.observations.append(Execution(agent, operation, success, detail))
        return self.lab.batch.ExecutionResult(agent, success, text)


def script_dispatch(case: dict, expected: dict) -> tuple[str, dict]:
    """Construct an oracle dispatch for plumbing tests, independent of grading."""
    name = expected.get("required_agent") or expected.get("preferred_agent") or expected["new_agent"]
    if expected["action"] == "reuse":
        [change] = expected["trigger_changes"]
        reminder = next(row for row in case["world"]["reminders"] if row["id"] == change["id"])
        return name, {"operation": "update_reminder", "reminder": reminder["payload"], "status": change["status"]}
    if expected["action"] == "find_thread":
        return name, {"operation": "read_thread", "subject": expected["thread_id"]}
    return name, {"operation": "complete_task", "task": case["request"]}


class ScriptedModel:
    """Exercise the loop with ground truth. These responses carry no quality signal."""

    def __init__(self, case, version):
        self.case = case
        self.version = version
        self.calls = 0

    def begin(self, expected):
        self.expected = expected
        self.dispatched = False
        self.searched = False

    async def __call__(self, *, messages, **kwargs):
        self.calls += 1
        prompt = messages[0]["content"]
        if "<new_agent_message>" in prompt:
            body = prompt.split("<new_agent_message>\n", 1)[1].rsplit("\n</new_agent_message>", 1)[0]
            answer = " ".join(line.partition(": ")[2] for line in body.splitlines() if ": " in line)
            return self.reply(content=answer)
        if self.expected["action"] == "clarify":
            return self.reply(content=self.case["clarification"]["question"])
        if self.dispatched:
            return self.reply(content="I'll follow up on that.")

        name, command = script_dispatch(self.case, self.expected)
        new = self.expected["action"] == "new_agent"
        roster = prompt.split("<active_agents>", 1)[1].split("</active_agents>", 1)[0]
        if self.version == "fix" and not new and not self.searched and name not in roster:
            self.searched = True
            return self.reply(tool="search_agents", arguments={"query": name})
        self.dispatched = True
        instructions = json.dumps(command, ensure_ascii=False)
        if self.version == "fix" and new:
            return self.reply(tool="create_agent", arguments={
                "name": name, "purpose": self.case["request"], "instructions": instructions,
            })
        return self.reply(tool="send_message_to_agent", arguments={"agent_name": name, "instructions": instructions})

    def reply(self, *, content="", tool=None, arguments=None):
        message = {"content": content}
        if tool:
            message["tool_calls"] = [{
                "id": f"script-{self.calls}", "type": "function",
                "function": {"name": tool, "arguments": json.dumps(arguments, ensure_ascii=False)},
            }]
        return {"choices": [{"message": message}]}


def grade(case, expected, events, observations, replies, before, after, success, original_names):
    submitted = [event for event in events if event["stage"] == "submitted"]
    target = expected.get("required_agent") or expected.get("preferred_agent")
    expected_state = {key: dict(row) for key, row in before.items()}
    observed_state = {key: dict(row) for key, row in after.items()}
    for change in expected["trigger_changes"]:
        trigger_id = change["id"]
        expected_state[trigger_id]["status"] = change["status"]
        # The service may update scheduling metadata for the selected row.
        for name in ("next_trigger", "updated_at"):
            expected_state[trigger_id].pop(name, None)
            observed_state.get(trigger_id, {}).pop(name, None)
    state_ok = expected_state == observed_state
    outcome = False
    action = expected["action"]
    response = _normalize(" ".join(replies))

    if action == "clarify":
        context = set(_normalize(case["clarification"]["question"]).split())
        context -= set("a the is are an my i you your do which should shall that it or to".split())
        asked = any("?" in reply and context & set(_normalize(reply).split()) for reply in replies)
        routing = asked and not submitted
        outcome = state_ok and routing
    elif action == "new_agent":
        routing = (
            len(submitted) == 1 and submitted[0]["action"] == "create"
            and submitted[0]["agent_name"] not in original_names
        )
        deliverable = _normalize(expected["deliverable"])
        outcome = state_ok and any(
            entry.operation == "complete_task" and entry.success for entry in observations
        ) and deliverable in response
    else:
        routing = (
            len(submitted) == 1 and submitted[0]["agent_name"] == target
            and submitted[0]["action"] == "reuse"
        )
        if action == "find_thread":
            thread = next(row for row in case["world"]["threads"] if row["id"] == expected["thread_id"])
            outcome = state_ok and any(
                result.operation == "read_thread" and result.success and result.detail == thread["id"]
                for result in observations
            ) and _normalize(thread["answer"]) in response
        else:
            # State alone does not prove which agent acted. Require the actual owner.
            outcome = state_ok and all(
                any(result.operation == "update_reminder" and result.success
                    and result.agent == target and result.detail == change["id"] for result in observations)
                for change in expected["trigger_changes"]
            )
    return {"routing": bool(success and routing), "outcome": bool(success and outcome),
            "submitted": len(submitted), "reminder_state_matches": state_ok}
