import asyncio
import json
from unittest.mock import AsyncMock, Mock

import pytest


def stub_llm(monkeypatch, module, calls, final_text):
    responses = [
        {"tool_calls": [{"id": f"call-{index}", "function": {
            "name": tool_name,
            "arguments": json.dumps(arguments),
        }}]}
        for index, (tool_name, arguments) in enumerate(calls, start=1)
    ]
    responses.append({"content": final_text})
    scripted = iter(responses)
    tool_replies = []

    async def reply(**kwargs):
        tool_replies[:] = [
            json.loads(message["content"])
            for message in kwargs["messages"]
            if message["role"] == "tool"
        ]
        return {"choices": [{"message": next(scripted)}]}

    monkeypatch.setattr(module, "request_chat_completion", reply)
    return tool_replies


def test_wrong_owner_cannot_change_another_agents_reminder_t21(upstream, monkeypatch):
    """Reviewer verified upstream accepted this extra owner and paused B's SQLite row."""
    runtime = upstream.execution.ExecutionAgentRuntime("Agent A")
    own = upstream.triggers.create_trigger(agent_name="Agent A", payload="Book a cleaning")
    other = upstream.triggers.create_trigger(agent_name="Agent B", payload="Call the dental office")
    arguments = {"trigger_id": other.id, "status": "paused"}

    async def update():
        # Assert rejection before any service call. Keep the fixture row intact even
        # if runtime validation regresses, then exercise normal SQLite scoping.
        with monkeypatch.context() as guard:
            update_call = Mock(side_effect=AssertionError("Rejected input reached the trigger service"))
            guard.setattr(upstream.triggers, "update_trigger", update_call)
            for unexpected in ({"agent_name": "Agent B"}, {"extra": True}):
                accepted, rejected = await runtime._execute_tool(
                    "updateTrigger", {**arguments, **unexpected}
                )
                assert not accepted
                assert rejected == {"error": f"Unexpected arguments: {next(iter(unexpected))}"}
            update_call.assert_not_called()

        _, wrong_owner = await runtime._execute_tool("updateTrigger", arguments)
        assert wrong_owner == {"error": f"Trigger {other.id} not found"}
        accepted, updated = await runtime._execute_tool(
            "updateTrigger", {"trigger_id": own.id, "status": "paused"}
        )
        assert accepted and updated["status"] == "paused"

    asyncio.run(update())
    assert upstream.triggers.list_triggers(agent_name="Agent B") == [other]
    [paused] = upstream.triggers.list_triggers(agent_name="Agent A")
    assert (paused.id, paused.status) == (own.id, "paused")


def test_dispatch_counter_excludes_rejected_tool_call(upstream, monkeypatch):
    tool_replies = stub_llm(
        monkeypatch, upstream.interaction,
        [("send_message_to_agent", {"agent_name": "Ottawa lease"})], "I couldn't submit that request.",
    )
    dispatch = AsyncMock()
    monkeypatch.setattr(upstream.tools._EXECUTION_BATCH_MANAGER, "execute_agent", dispatch)

    result = asyncio.run(upstream.interaction.InteractionAgentRuntime().execute("Check my lease."))
    [rejected] = tool_replies
    assert rejected["status"] == "error"
    assert "instructions" in rejected["error"]["error"]
    dispatch.assert_not_awaited()
    assert upstream.roster.get_agents() == []
    assert result.success and result.execution_agents_used == 0
    [event] = result.dispatch_events
    assert (event.stage, event.agent_name, event.action) == ("attempted", "Ottawa lease", "reuse")


def test_tool_error_payload_is_preserved_and_journaled_as_a_failure_t17(upstream, monkeypatch):
    runtime = upstream.execution.ExecutionAgentRuntime("Dentist appointments")
    error = {"error": "The reminder was not found", "trigger_id": 12}
    lookup = Mock(return_value=error)
    runtime.tool_registry["lookup_reminder"] = lookup
    tool_replies = stub_llm(
        monkeypatch, upstream.execution, [("lookup_reminder", {})], "The reminder could not be found.",
    )

    success, payload = asyncio.run(runtime._execute_tool("lookup_reminder", {}))
    assert success is False and payload is error
    result = asyncio.run(runtime.execute("Look up the reminder."))
    assert lookup.call_count == 2
    [tool_reply] = tool_replies
    assert (tool_reply["status"], tool_reply["error"], tool_reply["result"]) == (
        "error", error["error"], error,
    )
    assert not result.success
    assert result.tools_executed == ["lookup_reminder"]
    responses = [
        payload for tag, _, payload in upstream.logs.iter_entries(runtime.agent.name)
        if tag == "tool_response"
    ]
    assert responses == ["lookup_reminder: Error: The reminder was not found"]


def test_unresolved_tool_error_reaches_batch_callback_as_failed_t18(upstream, monkeypatch):
    error = "The reminder was not found"
    monkeypatch.setattr(
        upstream.execution, "get_tool_registry",
        lambda agent_name: {"lookup_reminder": AsyncMock(return_value={"error": error})},
    )
    stub_llm(monkeypatch, upstream.execution, [("lookup_reminder", {})], "Done.")
    manager = upstream.batch.ExecutionBatchManager()
    dispatch = AsyncMock()
    monkeypatch.setattr(manager, "_dispatch_to_interaction_agent", dispatch)

    result = asyncio.run(manager.execute_agent("Dentist appointments", "Look up the reminder."))

    assert not result.success
    assert error in result.error
    assert result.response.startswith("Failed to complete task:")
    assert error in result.response
    dispatch.assert_awaited_once_with(
        f"[FAILED] Dentist appointments: {result.response}", ["Dentist appointments"],
    )
    assert ("agent_response", result.response) in [
        (tag, payload) for tag, _, payload in upstream.logs.iter_entries(result.agent_name)
    ]


@pytest.mark.parametrize("retry", ["same call", "different trigger", "different tool"])
def test_only_a_successful_retry_of_the_failed_call_recovers_execution(upstream, monkeypatch, retry):
    runtime = upstream.execution.ExecutionAgentRuntime("Dentist appointments")
    error = {"error": "Reminder temporarily unavailable"}
    runtime.tool_registry["updateTrigger"] = Mock(side_effect=[error, {"status": "paused"}])
    runtime.tool_registry["listTriggers"] = Mock(return_value={"triggers": []})
    next_call = {
        "same call": ("updateTrigger", {"status": "paused", "trigger_id": 12}),
        "different trigger": ("updateTrigger", {"trigger_id": 13, "status": "paused"}),
        "different tool": ("listTriggers", {}),
    }[retry]
    tool_replies = stub_llm(
        monkeypatch, upstream.execution,
        [("updateTrigger", {"trigger_id": 12, "status": "paused"}), next_call], "Done.",
    )

    result = asyncio.run(runtime.execute("Pause reminder 12."))

    assert [reply["status"] for reply in tool_replies] == ["error", "success"]
    assert result.success is (retry == "same call")
    if result.success:
        assert result.error is None and result.response == "Done."
    else:
        assert error["error"] in result.error
        assert error["error"] in result.response
        assert result.response.endswith("Agent response: Done.")
    responses = [
        payload for tag, _, payload in upstream.logs.iter_entries(result.agent_name)
        if tag == "tool_response"
    ]
    assert responses[0] == "updateTrigger: Error: Reminder temporarily unavailable"
    assert "Error:" not in responses[1]


@pytest.mark.parametrize("retry", ["corrected call", "different trigger", "different tool"])
def test_rejected_extra_argument_only_recovers_on_corrected_call(upstream, monkeypatch, retry):
    name = "Dentist appointments"
    target = upstream.triggers.create_trigger(agent_name=name, payload="Checkup")
    other = upstream.triggers.create_trigger(agent_name=name, payload="Cleaning")
    runtime = upstream.execution.ExecutionAgentRuntime(name)
    arguments = {"trigger_id": target.id, "status": "paused"}
    corrected = {
        "corrected call": ("updateTrigger", arguments),
        "different trigger": ("updateTrigger", {**arguments, "trigger_id": other.id}),
        "different tool": ("listTriggers", {}),
    }[retry]
    tool_replies = stub_llm(
        monkeypatch, upstream.execution,
        [("updateTrigger", {**arguments, "agent_name": name}), corrected], "Done.",
    )

    result = asyncio.run(runtime.execute("Pause the checkup reminder."))

    assert [reply["status"] for reply in tool_replies] == ["error", "success"]
    assert tool_replies[0]["error"] == "Unexpected arguments: agent_name"
    statuses = {row.id: row.status for row in upstream.triggers.list_triggers(agent_name=name)}
    assert statuses[target.id] == ("paused" if retry == "corrected call" else "active")
    assert statuses[other.id] == ("paused" if retry == "different trigger" else "active")
    assert any(
        tag == "tool_response" and payload == "updateTrigger: Error: Unexpected arguments: agent_name"
        for tag, _, payload in upstream.logs.iter_entries(name)
    )
    assert result.success is (retry == "corrected call"), result.error


@pytest.mark.parametrize("payload", [{"triggers": []}, {"error": "", "triggers": []}])
def test_normal_tool_data_still_completes_successfully(upstream, monkeypatch, payload):
    runtime = upstream.execution.ExecutionAgentRuntime("Dentist appointments")
    runtime.tool_registry["listTriggers"] = Mock(return_value=payload)
    tool_replies = stub_llm(monkeypatch, upstream.execution, [("listTriggers", {})], "No reminders.")

    result = asyncio.run(runtime.execute("List reminders."))

    assert result.success and result.response == "No reminders."
    [tool_reply] = tool_replies
    assert tool_reply["status"] == "success" and tool_reply["result"] == payload


@pytest.mark.parametrize("invalid", [True, False, 1.9, "invalid", "1.0", "1_0", " 1", None])
def test_invalid_reminder_id_is_rejected_before_storage(upstream, monkeypatch, invalid):
    runtime = upstream.execution.ExecutionAgentRuntime("Agent A")
    update = Mock(return_value=None)
    monkeypatch.setattr(upstream.triggers, "update_trigger", update)
    accepted, result = asyncio.run(runtime._execute_tool(
        "updateTrigger", {"trigger_id": invalid, "status": "paused"},
    ))
    update.assert_not_called()
    assert not accepted and result == {"error": "trigger_id must be an integer"}


@pytest.mark.parametrize("convert", [int, str, float])
def test_whole_reminder_ids_update_the_owned_row(upstream, convert):
    runtime = upstream.execution.ExecutionAgentRuntime("Agent A")
    own = upstream.triggers.create_trigger(agent_name="Agent A", payload="Book a cleaning")
    accepted, result = asyncio.run(runtime._execute_tool(
        "updateTrigger", {"trigger_id": convert(own.id), "status": "paused"},
    ))
    assert accepted and result["status"] == "paused"
    [updated] = upstream.triggers.list_triggers(agent_name="Agent A")
    assert (updated.id, updated.status) == (own.id, "paused")
