import asyncio
import json
from unittest.mock import AsyncMock
from xml.etree import ElementTree

import pytest


def routed_agents(prompt):
    inner = prompt.split("<active_agents>", 1)[1].split("</active_agents>", 1)[0]
    return ElementTree.fromstring(f"<active_agents>{inner}</active_agents>").findall("agent")


def send(name, instructions="Check this task."):
    return "send_message_to_agent", {"agent_name": name, "instructions": instructions}


def create(name, instructions):
    return "create_agent", {"name": name, "purpose": "Model summary", "instructions": instructions}


@pytest.fixture
def executor(upstream, monkeypatch):
    """Run real dispatch and batching against a local executor with no model calls."""
    completed = []
    batch = upstream.tools._EXECUTION_BATCH_MANAGER
    finish = AsyncMock()
    monkeypatch.setattr(batch, "_dispatch_to_interaction_agent", finish)

    class FakeExecutor:
        def __init__(self, agent_name):
            self.name = agent_name

        async def execute(self, instructions):
            tool_args = json.loads(instructions) if instructions.startswith("{") else None
            if tool_args is not None:
                runtime = upstream.execution.ExecutionAgentRuntime(self.name)
                ok, response = await runtime._execute_tool("updateTrigger", tool_args)
                assert ok and response["status"] == "paused"
            completed.append(self.name)
            return upstream.execution.ExecutionResult(self.name, True, "Done.")

    monkeypatch.setattr(upstream.batch, "ExecutionAgentRuntime", FakeExecutor)
    return completed


async def run_and_drain(upstream, query):
    result = await upstream.interaction.InteractionAgentRuntime().execute(query)
    tasks = asyncio.all_tasks() - {asyncio.current_task()}
    if tasks:
        await asyncio.gather(*tasks)
    return result


@pytest.mark.parametrize("existing", [None, "Ottawa lease"])
def test_explicit_create_submits_once_and_stores_first_instruction_t01_t12_t20(
    upstream, script_model, executor, existing
):
    if existing:
        upstream.roster.create(existing, "Email the landlord.")
    name = "New piano tuning"
    instruction = "Draft a note to the piano tuner. " * 9
    script_model([create(name, instruction)], "I started the draft.")
    result = asyncio.run(run_and_drain(upstream, "Help me contact a piano tuner."))

    assert result.success and result.execution_agents_used == 1
    assert executor == [name]
    expected = [existing, name] if existing else [name]
    assert upstream.roster.get_agents() == expected
    entry = upstream.roster.get_entries()[-1]
    assert entry.purpose == instruction[:160]
    assert entry.created_at and entry.last_dispatch_at
    assert [event.stage for event in result.dispatch_events] == ["attempted", "submitted", "completed"]
    assert {event.action for event in result.dispatch_events} == {"create"}
    assert {event.agent_name for event in result.dispatch_events} == {name}
    assert len({event.request_id for event in result.dispatch_events}) == 1


@pytest.mark.parametrize("position", [0, 10])
def test_old_or_middle_match_is_found_and_reused_t04_t05(upstream, script_model, executor, position):
    names = [f"Budget project {n}" for n in range(20)]
    names.insert(position, "Ottawa lease")
    path = upstream.data_dir / "execution_agents" / "roster.json"
    path.write_text(json.dumps(names), encoding="utf-8")
    model = script_model([send("Ottawa lease")], "I'll check.")
    result = asyncio.run(run_and_drain(upstream, "Did I get a reply on the Ottawa lease?"))
    assert result.success and executor == ["Ottawa lease"]
    assert routed_agents(model.prompts[0])[0].attrib["name"] == "Ottawa lease"
    assert upstream.roster.get_agents() == names


def test_previous_user_intent_and_purpose_distinguish_near_names_t06_t07(
    upstream, script_model, executor
):
    upstream.roster.create("Ottawa lease", "Ask the landlord about renting the apartment.")
    upstream.roster.create("Ottawa condo", "Find the condo association's building rules.")
    for n in range(10):
        upstream.roster.create(f"Budget project {n}", "Review quarterly spending.")
    upstream.interaction.InteractionAgentRuntime().conversation_log.record_user_message(
        "Did the landlord get back to me about renting the apartment?"
    )
    model = script_model([send("Ottawa lease")], "I'll check the thread.")
    result = asyncio.run(run_and_drain(upstream, "Can you follow up on that?"))
    assert routed_agents(model.prompts[0])[0].attrib["name"] == "Ottawa lease"
    assert result.success and executor == ["Ottawa lease"]


@pytest.mark.parametrize("clarify", [False, True])
def test_reminder_evidence_and_ambiguity_t09_t10_t11(upstream, script_model, executor, clarify):
    upstream.roster.create("Family calendar", "Track family tasks.")
    upstream.roster.create("Health admin", "Track health tasks.")
    kim = upstream.triggers.create_trigger(agent_name="Family calendar", payload="Dentist with Dr. Kim")
    lee = upstream.triggers.create_trigger(agent_name="Health admin", payload="Dentist with Dr. Lee")
    for n in range(10):
        upstream.roster.create(f"Budget project {n}", "Review quarterly spending.")

    ready = [send("Family calendar", json.dumps({"trigger_id": kim.id, "status": "paused"}))]
    if clarify:
        model = script_model("Which dentist, Dr. Kim or Dr. Lee?", ready, "Paused.")
    else:
        model = script_model(ready, "Paused.")

    async def interaction():
        if clarify:
            first = await run_and_drain(upstream, "Pause my dentist reminder.")
            visible = {agent.attrib.get("reminder") for agent in routed_agents(model.prompts[0])}
            assert {kim.payload, lee.payload} <= visible
            assert first.response == "Which dentist, Dr. Kim or Dr. Lee?"
            assert first.dispatch_events == []
            assert upstream.triggers.list_triggers(agent_name="Family calendar") == [kim]
            assert upstream.triggers.list_triggers(agent_name="Health admin") == [lee]
        query = "Dr. Kim." if clarify else "Pause my dentist reminder with Dr. Kim."
        return await run_and_drain(upstream, query)

    result = asyncio.run(interaction())
    [updated] = upstream.triggers.list_triggers(agent_name="Family calendar")
    assert (updated.id, updated.status) == (kim.id, "paused")
    assert upstream.triggers.list_triggers(agent_name="Health admin") == [lee]
    assert routed_agents(model.prompts[-1])[0].attrib["name"] == "Family calendar"
    assert result.success and executor == ["Family calendar"]


def test_independent_tasks_enter_execution_in_parallel_t13(upstream, script_model, monkeypatch):
    names = ["Monthly email", "Ottawa lease"]
    for name in names:
        upstream.roster.create(name, "Track open work.")
    script_model([send(name) for name in names], "Working on both.")
    manager = upstream.tools._EXECUTION_BATCH_MANAGER
    monkeypatch.setattr(manager, "_dispatch_to_interaction_agent", AsyncMock())

    async def scenario():
        both_started = asyncio.Event()
        entered = []

        class PairedExecutor:
            def __init__(self, agent_name):
                self.name = agent_name

            async def execute(self, instructions):
                entered.append(self.name)
                if len(entered) == len(names):
                    both_started.set()
                await asyncio.wait_for(both_started.wait(), timeout=1)
                return upstream.execution.ExecutionResult(self.name, True, "Done")

        monkeypatch.setattr(upstream.batch, "ExecutionAgentRuntime", PairedExecutor)
        result = await run_and_drain(upstream, "Check both.")
        assert result.success and both_started.is_set()
        assert len({event.request_id for event in result.dispatch_events}) == 2
        assert result.execution_agents_used == 2

    asyncio.run(scenario())


@pytest.mark.parametrize("senders", [[], ["Agent A"], ["Agent A", "Agent B"]])
def test_callback_uses_bounded_context_and_structured_senders_t14_t22(
    upstream, script_model, executor, senders
):
    for name in ["Agent A", "Agent B", *(f"Unrelated {n}" for n in range(18))]:
        upstream.roster.create(name, "Check the task.")
    follow_up = [[send(senders[0])]] if senders else []
    model = script_model(*follow_up, "Received.")
    callback = "The email says Research & Development <draft>."

    async def scenario():
        if senders:
            result = upstream.execution.ExecutionResult
            manager = upstream.batch.ExecutionBatchManager()
            for sender in senders:
                await manager._register_pending_execution(sender, "Check", sender)
            batch_id = manager._batch_state.batch_id
            for sender in senders:
                body = callback
                if len(senders) == 1:
                    # Result text can contain a second rendered line without a second sender.
                    body += "\n" + manager._format_batch_payload([result("Agent B", True, "updated")])
                await manager._complete_execution(batch_id, result(sender, True, body), sender)
        else:
            watcher = upstream.watcher.ImportantEmailWatcher()
            await watcher._dispatch_summary(callback)
        while tasks := asyncio.all_tasks() - {asyncio.current_task()}:
            await asyncio.gather(*tasks)

    asyncio.run(scenario())
    nodes = routed_agents(model.prompts[0])
    assert callback in model.prompts[0].split("<new_agent_message>", 1)[1]
    assert len(nodes) <= 8
    assert len(model.prompts[0].split("<active_agents>")[1].split("</active_agents>")[0].encode()) <= 2048
    assert {node.attrib["name"] for node in nodes if node.attrib.get("sender") == "true"} == set(senders)
    assert executor == senders[:1]


def test_search_is_bounded_pages_and_refines_to_the_sixth_match_t16(upstream):
    for n in range(6):
        upstream.roster.create(f"Ottawa lease project {n}", f"Ask about apartment option {n}.")
    empty = upstream.tools.handle_tool_call("search_agents", {"query": "unicorn"})
    assert empty.payload == {"agents": [], "cursor": None}
    first = upstream.tools.handle_tool_call("search_agents", {"query": "Ottawa lease", "limit": 9})
    assert first.success and len(first.payload["agents"]) == 5
    assert len(json.dumps(first.payload).encode()) <= 1024
    second = upstream.tools.handle_tool_call("search_agents", {
        "query": "Ottawa lease", "cursor": first.payload["cursor"],
    })
    assert [row["name"] for row in second.payload["agents"]] == ["Ottawa lease project 0"]
    refined = upstream.tools.handle_tool_call("search_agents", {"query": "Ottawa lease project 0"})
    assert refined.payload["agents"][0]["name"] == "Ottawa lease project 0"
    assert len(upstream.roster.get_agents()) == 6

    upstream.roster.create("Notes", "Keep a list of books.")
    upstream.roster.create("Set", "An old task with a name that is normally filtered as a keyword.")
    exact = upstream.tools.handle_tool_call("search_agents", {"query": "Set"})
    assert exact.payload["agents"][0]["name"] == "Set"


def test_search_pages_through_all_reminder_only_matches(upstream):
    names = {f"Appointment organiser {index:02d}" for index in range(40)}
    for name in sorted(names):
        upstream.roster.create(name, "Keep track of upcoming appointments.")
        upstream.triggers.create_trigger(agent_name=name, payload="Dentist appointment")

    cursor = None
    seen = []
    for _ in range(len(names)):
        result = upstream.tools.handle_tool_call(
            "search_agents", {"query": "dentist", "cursor": cursor},
        )
        assert result.success
        page = result.payload
        assert 1 <= len(page["agents"]) <= 5
        assert len(json.dumps(page).encode("utf-8")) <= 1024
        seen.extend(agent["name"] for agent in page["agents"])
        if page["cursor"] is None:
            break
        assert page["cursor"] != cursor
        cursor = page["cursor"]
    else:
        pytest.fail("Search cursor did not terminate")

    assert len(seen) == len(names), f"Search returned {len(seen)} of {len(names)} matching agents"
    assert len(set(seen)) == len(seen)
    assert set(seen) == names


def test_unknown_reuse_search_then_dispatch_creates_nothing_t19(upstream, script_model, executor):
    upstream.roster.create("Ottawa lease", "Ask the landlord about renting the apartment.")
    path = upstream.data_dir / "triggers.db"
    before_database = path.read_bytes()
    model = script_model(
        [send("Ottawa apartment lease")],
        [("search_agents", {"query": "Ottawa lease"})],
        [send("Ottawa lease")],
        "I found it.",
    )
    result = asyncio.run(run_and_drain(upstream, "Check the lease."))
    rejected = model.replies[1]["1-0"]
    assert rejected["status"] == "error"
    assert rejected["error"]["close_matches"] == ["Ottawa lease"]
    assert model.replies[2]["2-0"]["result"]["agents"][0]["name"] == "Ottawa lease"
    assert result.success and result.execution_agents_used == 1
    assert result.agent_searches == 1
    assert [event.stage for event in result.dispatch_events] == [
        "attempted", "attempted", "submitted", "completed",
    ]
    assert executor == ["Ottawa lease"]
    assert upstream.roster.get_agents() == ["Ottawa lease"]
    assert path.read_bytes() == before_database
    assert upstream.logs.load_transcript("Ottawa apartment lease") == ""


def test_search_context_counts_bytes_each_time_it_is_sent_to_the_model(upstream, script_model):
    upstream.roster.create("Ottawa lease", "Check the lease.")
    model = script_model(
        [("search_agents", {"query": "renting"})],
        [("search_agents", {"query": "Ottawa lease"})],
        "I found the prior task.",
    )
    runtime = upstream.interaction.InteractionAgentRuntime()
    result = asyncio.run(runtime.execute("Revisit the lease."))
    _, tail = model.prompts[0].split("<active_agents>", 1)
    roster = "<active_agents>" + tail.split("</active_agents>", 1)[0] + "</active_agents>"
    first = json.dumps(model.replies[1]["1-0"])
    second = json.dumps(model.replies[2]["2-0"])
    expected = len(roster.encode()) * 3 + 2 * len(first.encode()) + len(second.encode())
    assert result.success
    assert result.agent_searches == 2
    assert result.routing_context_bytes == expected

    loop_limit = runtime.MAX_TOOL_ITERATIONS
    repeated = script_model(*([("search_agents", {"query": "renting"})] for _ in range(loop_limit)))
    exhausted = asyncio.run(runtime.execute("Try to find the earlier request."))
    assert exhausted.success and exhausted.error is None and exhausted.response.endswith("?")
    assert exhausted.agent_searches == len(repeated.prompts) == loop_limit


@pytest.mark.parametrize("last_turn", ["search", "text", "tool"])
@pytest.mark.parametrize("callback", [False, True])
def test_exhausted_search_after_acknowledgement_logs_clarification_once(
    upstream, script_model, callback, last_turn,
):
    runtime = upstream.interaction.InteractionAgentRuntime()
    ack = "Looking into it."
    clarification = "Could you share another detail so I can narrow the search?"
    search = [("search_agents", {"query": "dentist"})]
    final = search
    if last_turn != "search":
        clarification = "Which dentist?"
        final = clarification if last_turn == "text" else [("send_message_to_user", {"message": clarification})]
    script_model(
        [("send_message_to_user", {"message": ack})],
        *([search] * (runtime.MAX_TOOL_ITERATIONS - 2)),
        final,
    )
    run = runtime.handle_agent_message if callback else runtime.execute
    result = asyncio.run(run("Find the earlier dentist task."))
    assert result.success and result.agent_searches >= runtime.MAX_TOOL_ITERATIONS - 2
    assert result.response == clarification
    replies = [text for tag, _, text in runtime.conversation_log.iter_entries() if tag == "poke_reply"]
    assert replies == [ack, clarification]


@pytest.mark.xfail(
    strict=True,
    reason="known gap: plain-text clarification after one successful search is hidden by an earlier acknowledgement; see SUBMISSION.md",
)
@pytest.mark.parametrize("callback", [False, True], ids=["user-turn", "callback-turn"])
def test_successful_search_after_acknowledgement_delivers_clarification(upstream, script_model, callback):
    reminders = {"Family calendar": "Dentist with Dr. Kim", "Health admin": "Dentist with Dr. Lee"}
    for name, reminder in reminders.items():
        upstream.roster.create(name, "Keep track of upcoming appointments.")
        upstream.triggers.create_trigger(agent_name=name, payload=reminder)

    runtime = upstream.interaction.InteractionAgentRuntime()
    ack = "I'll check."
    clarification = "Which dentist, Kim or Lee?"
    model = script_model(
        [("send_message_to_user", {"message": ack})],
        [("search_agents", {"query": "dentist"})],
        clarification,
    )
    run = runtime.handle_agent_message if callback else runtime.execute
    result = asyncio.run(run("Find the earlier dentist task."))

    assert result.success and result.agent_searches == 1
    search = model.replies[2]["2-0"]
    assert search["status"] == "success"
    assert {agent["name"]: agent["reminder"] for agent in search["result"]["agents"]} == reminders
    replies = [text for tag, _, text in runtime.conversation_log.iter_entries() if tag == "poke_reply"]
    assert replies == [ack, clarification]


def test_normal_tool_reply_is_not_sent_again(upstream, script_model):
    runtime = upstream.interaction.InteractionAgentRuntime()
    reply = "Which dentist?"
    script_model([("send_message_to_user", {"message": reply})], reply)
    result = asyncio.run(runtime.execute("Find the earlier dentist task."))
    assert result.success and result.response == reply
    assert [text for tag, _, text in runtime.conversation_log.iter_entries() if tag == "poke_reply"] == [reply]


@pytest.mark.parametrize("target_page", [6, 7, 8])
def test_search_cursor_budget_leaves_a_dispatch_or_clarifying_reply(
    upstream, monkeypatch, executor, target_page,
):
    names = [f"Dentist file {index:02d}" for index in range(40)]
    path = upstream.data_dir / "execution_agents" / "roster.json"
    path.write_text(json.dumps(names), encoding="utf-8")
    target = names[-1 - (target_page - 1) * 5]
    pages = []
    blocked = []
    calls = 0

    async def model(*, messages, system, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 7:
            assert "two model turns left" in system
        arguments = {"query": "dentist"}
        name = "search_agents"
        if messages[-1]["role"] == "tool":
            tool = json.loads(messages[-1]["content"])
            if tool["tool"] == "send_message_to_agent":
                return {"choices": [{"message": {"content": "I've asked the right agent to check."}}]}
            if tool["status"] == "error":
                blocked.append(tool["error"]["message"])
                return {"choices": [{"message": {"content": "Which dentist should I look for?"}}]}
            page = tool["result"]
            pages.append([agent["name"] for agent in page["agents"]])
            if target in pages[-1]:
                name, arguments = send(target)
            else:
                arguments["cursor"] = page["cursor"]
        return {"choices": [{"message": {"tool_calls": [{
            "id": f"tool-{calls}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(arguments)},
        }]}}]}

    monkeypatch.setattr(upstream.interaction, "request_chat_completion", model)
    query = "Look up my earlier dentist task."
    result = asyncio.run(run_and_drain(upstream, query))

    assert result.success and result.error is None
    assert calls == upstream.interaction.InteractionAgentRuntime.MAX_TOOL_ITERATIONS
    assert len(pages) == 6
    assert all(len(page) == 5 for page in pages)
    if target_page == 6:
        assert executor == [target] and not blocked
        assert result.response == "I've asked the right agent to check."
    else:
        assert not executor and not result.dispatch_events
        assert blocked and all(word in blocked[0].lower() for word in ("dispatch", "narrower", "ask"))
        assert result.response == "Which dentist should I look for?"
    runtime = upstream.interaction.InteractionAgentRuntime()
    assert ("poke_reply", result.response) in [(tag, text) for tag, _, text in runtime.conversation_log.iter_entries()]


@pytest.mark.parametrize("dispatch_first", [True, False])
def test_iteration_limit_preserves_a_submitted_dispatch(upstream, script_model, executor, dispatch_first):
    upstream.roster.create("Dentist file", "Follow up about the checkup.")
    runtime = upstream.interaction.InteractionAgentRuntime()
    searches = [[("search_agents", {"query": "dentist"})]] * (runtime.MAX_TOOL_ITERATIONS - 1)
    dispatch = [send("Dentist file")]
    steps = [dispatch, *searches] if dispatch_first else [*searches, dispatch]
    model = script_model(*steps)
    result = asyncio.run(run_and_drain(upstream, "Find the earlier dentist task."))

    assert len(model.prompts) == runtime.MAX_TOOL_ITERATIONS
    assert result.success and result.error is None and result.execution_agents_used == 1
    assert executor == ["Dentist file"]
    assert [event.stage for event in result.dispatch_events] == ["attempted", "submitted", "completed"]
    assert "queued" in result.response.lower()
    replies = [text for tag, _, text in runtime.conversation_log.iter_entries() if tag == "poke_reply"]
    assert replies == [result.response]


def test_create_collision_reserves_an_alternative_without_dispatching(
    upstream, script_model, executor
):
    upstream.roster.create("Email Alice", "Follow up about lunch.")
    model = script_model([create("email-alice", "Follow up about paperwork.")], "Name needed.")
    result = asyncio.run(run_and_drain(upstream, "Ask Alice about the paperwork."))
    assert result.success and result.execution_agents_used == 0
    assert [event.stage for event in result.dispatch_events] == ["attempted"]
    assert executor == []
    assert upstream.roster.get_agents() == ["Email Alice"]
    rejected = model.replies[1]["1-0"]
    assert rejected["status"] == "error"
    assert rejected["error"]["existing_agent"] == "Email Alice"
    assert rejected["error"]["alternative_name"] == "email-alice 2"

    script_model([create(rejected["error"]["alternative_name"], "Follow up about paperwork.")], "Started.")
    retry = asyncio.run(run_and_drain(upstream, "Use a new agent for paperwork."))
    assert retry.success and retry.execution_agents_used == 1
    assert executor == ["email-alice 2"]
    assert upstream.roster.get_agents() == ["Email Alice", "email-alice 2"]
