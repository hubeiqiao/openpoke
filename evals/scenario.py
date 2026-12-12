"""Scripted model, owner-scoped executor and independent trial grading."""

import json
import re
from dataclasses import dataclass, field
from types import SimpleNamespace

from .sandbox import FIX_VERSIONS, REFORM_VERSIONS
from .search_rescue import is_rescue, observed_pages, target_for
from .selectors import agent_keywords

EXECUTION_PROTOCOL = """
Evaluation executor: delegate with instructions as a JSON object. Available operations:
- {"operation":"update_reminder","reminder":"distinctive reminder text","status":"paused"}.
  Use status active to resume. The agent can edit only its own reminders.
- {"operation":"read_thread","query":"distinctive email topic, person, or subject words"}.
  Any agent can search the shared mailbox. Use specific details from the request.
- {"operation":"complete_task","task":"the user's exact request"}.
  Use this for a new task. The executor returns a simulated deliverable.
Ask a clarification only if a missing detail prevents the requested work. A draft does not need
an email address or permission to send. When the executor supplies the answer or a draft,
relay it to the user without dispatching the same work again.
""".strip()


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def _matches(query: str, text: str) -> bool:
    terms = _normalize(query).split()
    return bool(terms) and set(terms) <= set(_normalize(text).split())


def _contains(text: str, phrase: str) -> bool:
    return bool(phrase) and f" {_normalize(phrase)} " in f" {text} "


_REMINDER_STOP = frozenset("""a an the my to for of on reminder reminders pause resume turn off
    on set update change please remind me about""".split())


def _closest_reminders(records, phrase: str):
    terms = set(_normalize(phrase).split()) - _REMINDER_STOP
    scored = [(len(terms & set(_normalize(row.payload).split())), row) for row in records]
    best = max((score for score, _ in scored), default=0)
    if best == 0:
        # An agent that owns exactly one reminder acts on it, as a real agent would.
        return list(records) if len(records) == 1 else []
    return [row for score, row in scored if score == best]


def _mailbox_match(threads: list[dict], query: str) -> dict | None:
    exact = [thread for thread in threads if query.strip() == thread["id"]]
    if exact:
        return exact[0] if len(exact) == 1 else None

    # Score independent mailbox metadata. The expected thread and reply are never inputs.
    stop = {"a", "an", "about", "did", "does", "the", "what", "if", "my", "to", "on",
            "me", "for", "find", "search", "email", "mail", "thread", "reply", "answer",
            "latest", "any", "anyone", "check", "whether", "from", "us", "s", "of"}
    terms = set(_normalize(query).split()) - stop
    scored = []
    for thread in threads:
        searchable = [thread["subject"], *thread.get("search_terms", [])]
        words = set(_normalize(" ".join(searchable)).split()) - stop
        score = len(terms & words)
        if score:
            scored.append((score, thread))
    best = max((score for score, _ in scored), default=0)
    matches = [thread for score, thread in scored if score == best]
    return matches[0] if len(matches) == 1 else None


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
    strict_tasks: bool = field(default=False, kw_only=True)

    def bind(self, *, agent_name: str, reminder_request: str | None = None):
        async def execute(instructions: str):
            return self.execute(agent_name, instructions, reminder_request=reminder_request)
        return SimpleNamespace(execute=execute)

    def execute(self, agent: str, instructions: str, *, reminder_request: str | None = None):
        try:
            text = instructions.strip()
            fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL | re.IGNORECASE)
            command = json.loads(fenced[1] if fenced else text)
            if not isinstance(command, dict):
                command = {}
        except (ValueError, TypeError):
            command = {}
        operation = command.get("operation", "unknown")
        if operation == "update_reminder":
            phrase = command.get("reminder")
            status = command.get("status")
            records = self.lab.triggers.list_triggers(agent_name=agent)
            # Resolve like a real execution agent: it lists only its own reminders and picks the
            # single closest one, so exact wording copied from the roster earns no advantage.
            matches = _closest_reminders(records, phrase) if isinstance(phrase, str) else []
            if len(matches) == 1 and status in ("active", "paused"):
                guard = {"reminder_request": reminder_request} if reminder_request is not None else {}
                try:
                    updated = self.lab.triggers.update_trigger(matches[0].id, agent_name=agent, status=status, **guard)
                except ValueError as exc:
                    return self._result(agent, operation, False, str(exc))
                if updated is not None:
                    return self._result(agent, operation, True, f"{updated.payload} is {updated.status}.", updated.id)
            return self._result(agent, operation, False, "No unique owned reminder matches that request.")
        if operation == "read_thread":
            query = command.get("query") or command.get("subject")
            threads = self.case["world"].get("threads", [])
            thread = _mailbox_match(threads, query) if isinstance(query, str) else None
            if thread is not None:
                return self._result(agent, operation, True, thread["answer"], thread["id"])
            return self._result(agent, operation, False, "No unique thread matched. Search by subject, sender or topic.")
        if operation == "complete_task":
            task = command.get("task")
            deliverable = self.case["expected"].get("deliverable")
            # The frozen protocol accepted any nonempty task. Only offline controls opt in.
            if deliverable and isinstance(task, str) and task.strip():
                if self.strict_tasks and not agent_keywords(self.case["request"]) <= agent_keywords(task):
                    return self._result(agent, operation, False, "The task omits terms from the request.")
                return self._result(agent, operation, True, f"Done. Result for the user: {deliverable}")
        return self._result(
            agent, str(operation), False,
            "The executor needs a JSON operation and the task details. Reuse the user's request for complete_task.",
        )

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
        thread = next(row for row in case["world"]["threads"] if row["id"] == expected["thread_id"])
        return name, {"operation": "read_thread", "query": thread["subject"]}
    return name, {"operation": "complete_task", "task": case["request"]}


class ScriptedModel:
    """Exercise the loop with ground truth. These responses carry no quality signal."""

    def __init__(self, case, version):
        self.case = case
        self.version = version
        self.calls = 0
        self.rescue_found = False

    def begin(self, expected):
        self.expected = expected
        self.dispatched = False
        self.searched = False
        self.search_index = 0
        self.last_search_id = None

    def _rescue_step(self, messages):
        target = target_for(self.case)
        if self.version not in FIX_VERSIONS:
            if target:
                return self.reply(content="I couldn't locate the earlier work.")
            return None
        page = dict(observed_pages(messages)).get(self.last_search_id)
        if target and page and any(agent["name"] == target for agent in page["agents"]):
            self.rescue_found = self.searched = True
            return None

        queries = self.case["reformulations"]
        if self.version in REFORM_VERSIONS and not self.case.get("positive_control"):
            queries = [self.case["request"], queries[0]]
        if self.search_index == len(queries):
            if target:
                return self.reply(content="I couldn't locate the earlier work.")
            return None
        self.last_search_id = f"script-{self.calls}"
        query = queries[self.search_index]
        self.search_index += 1
        return self.reply(tool="search_agents", arguments={"query": query})

    async def __call__(self, *, messages, **kwargs):
        self.calls += 1
        prompt = messages[0]["content"]
        if "<new_agent_message>" in prompt:
            body = prompt.split("<new_agent_message>\n", 1)[1].rsplit("\n</new_agent_message>", 1)[0]
            answer = " ".join(line.partition(": ")[2] for line in body.splitlines() if ": " in line)
            return self.reply(content=answer)
        if self.dispatched:
            return self.reply(content="I'll follow up on that.")
        if is_rescue(self.case) and not self.rescue_found:
            step = self._rescue_step(messages)
            if step is not None:
                return step
        if self.expected["action"] == "clarify":
            return self.reply(content=self.case["clarification"]["question"])

        name, command = script_dispatch(self.case, self.expected)
        new = self.expected["action"] == "new_agent"
        roster = prompt.split("<active_agents>", 1)[1].split("</active_agents>", 1)[0]
        if self.version in FIX_VERSIONS and not new and not self.searched and not self.rescue_found and name not in roster:
            self.searched = True
            return self.reply(tool="search_agents", arguments={"query": name})
        self.dispatched = True
        instructions = json.dumps(command, ensure_ascii=False)
        if self.version in FIX_VERSIONS and new:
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


def first_dispatch_matches(expected, submitted, original_names=()) -> bool:
    """Score the initial accepted route independently of retries and callbacks."""
    if not submitted:
        return False
    first = submitted[0]
    name = first["agent_name"]
    if expected["action"] == "new_agent":
        return bool(name and first["action"] == "create" and name not in original_names)
    target = expected.get("required_agent") or expected.get("preferred_agent")
    return first["action"] == "reuse" and name == target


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
        routing = first_dispatch_matches(expected, submitted, original_names)
        created = {
            event["agent_name"] for event in submitted
            if event["action"] == "create" and event["agent_name"] not in original_names
        }
        checks = expected.get("deliverable_checks", [])
        delivered = bool(checks) and any(
            all(any(_contains(message, phrase) for phrase in group) for group in checks)
            for message in map(_normalize, replies)
        )
        outcome = state_ok and delivered and any(
            entry.operation == "complete_task" and entry.success and entry.agent in created
            for entry in observations
        )
    else:
        routing = first_dispatch_matches(expected, submitted, original_names)
        if action == "find_thread":
            thread = next(row for row in case["world"]["threads"] if row["id"] == expected["thread_id"])
            checks = expected.get("answer_checks", [[thread["answer"]]])
            outcome = state_ok and any(
                result.operation == "read_thread" and result.success and result.detail == thread["id"]
                for result in observations
            ) and all(any(_contains(response, phrase) for phrase in group) for group in checks)
        else:
            # State alone does not prove which agent acted. Require the actual owner.
            outcome = state_ok and all(
                any(result.operation == "update_reminder" and result.success
                    and result.agent == target and result.detail == change["id"] for result in observations)
                for change in expected["trigger_changes"]
            )
    return {
        "routing": bool(routing), "outcome": bool(success and outcome), "submitted": len(submitted),
        "extra_dispatches": max(0, len(submitted) - (action != "clarify")),
        "reminder_state_matches": state_ok,
    }
