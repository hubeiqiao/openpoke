import asyncio
import json
from unittest.mock import AsyncMock, Mock


def stub_llm(monkeypatch, module, tool_name, arguments, final_text):
    responses = iter([
        {"tool_calls": [{"id": "call-1", "function": {
            "name": tool_name,
            "arguments": json.dumps(arguments),
        }}]},
        {"content": final_text},
    ])
    tool_replies = []

    async def reply(**kwargs):
        tool_replies.extend(
            json.loads(message["content"])
            for message in kwargs["messages"]
            if message["role"] == "tool"
        )
        return {"choices": [{"message": next(responses)}]}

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
        monkeypatch, upstream.interaction, "send_message_to_agent",
        {"agent_name": "Ottawa lease"}, "I couldn't submit that request.",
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


def test_upstream_tool_error_is_reported_as_execution_success(upstream, monkeypatch):
    runtime = upstream.execution.ExecutionAgentRuntime("Dentist appointments")
    error = {"error": "The reminder was not found"}
    lookup = Mock(return_value=error)
    runtime.tool_registry["lookup_reminder"] = lookup
    tool_replies = stub_llm(
        monkeypatch,
        upstream.execution,
        "lookup_reminder",
        {},
        "The reminder could not be found.",
    )

    # UPSTREAM BUG: fixed in commit 2
    assert asyncio.run(runtime._execute_tool("lookup_reminder", {})) == (True, error)
    result = asyncio.run(runtime.execute("Look up the reminder."))
    assert lookup.call_count == 2
    [tool_reply] = tool_replies
    # UPSTREAM BUG: fixed in commit 2
    assert (tool_reply["status"], tool_reply["result"]) == ("success", error)
    # UPSTREAM BUG: fixed in commit 2
    assert result.success
    assert result.tools_executed == ["lookup_reminder"]
