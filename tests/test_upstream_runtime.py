import asyncio
import inspect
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


def test_upstream_unknown_name_creates_and_dispatches_new_agent(upstream, monkeypatch):
    known, unknown = "Ottawa lease", "Ottawa apartment lease"
    instructions = "Check whether the landlord replied."
    upstream.roster.add_agent(known)

    async def submit():
        result = upstream.tools.handle_tool_call(
            "send_message_to_agent", {"agent_name": unknown, "instructions": instructions}
        )
        # Let the scheduled execution reach the stub.
        await asyncio.sleep(0)
        return result

    dispatch = AsyncMock(return_value=upstream.execution.ExecutionResult(unknown, True, "Done"))
    monkeypatch.setattr(upstream.tools._EXECUTION_BATCH_MANAGER, "execute_agent", dispatch)
    result = asyncio.run(submit())

    # UPSTREAM BUG: fixed in commit 2
    assert result.success and result.payload == {
        "status": "submitted", "agent_name": unknown, "new_agent_created": True
    }
    upstream.roster.load()
    # UPSTREAM BUG: fixed in commit 2
    assert upstream.roster.get_agents() == [known, unknown]
    # UPSTREAM BUG: fixed in commit 2
    dispatch.assert_awaited_once_with(unknown, instructions)
    # UPSTREAM BUG: fixed in commit 2
    assert instructions in upstream.logs.load_transcript(unknown)


def test_upstream_update_trigger_registry_exposes_bound_owner_argument(upstream):
    runtime = upstream.execution.ExecutionAgentRuntime("Agent A")
    schema = next(
        item["function"]["parameters"] for item in runtime.tool_schemas
        if item["function"]["name"] == "updateTrigger"
    )
    assert schema["additionalProperties"] is False
    assert "agent_name" not in schema["properties"]

    update = runtime.tool_registry["updateTrigger"]
    # UPSTREAM BUG: fixed in commit 2
    assert inspect.signature(update).parameters["agent_name"].default == "Agent A"


def test_upstream_update_trigger_defaults_to_runtime_owner_in_sqlite(upstream):
    runtime = upstream.execution.ExecutionAgentRuntime("Agent A")
    own = upstream.triggers.create_trigger(agent_name="Agent A", payload="Book a cleaning")
    other = upstream.triggers.create_trigger(agent_name="Agent B", payload="Call the dental office")

    async def update():
        other_result = await runtime._execute_tool(
            "updateTrigger", {"trigger_id": other.id, "status": "paused"}
        )
        own_result = await runtime._execute_tool(
            "updateTrigger", {"trigger_id": own.id, "status": "paused"}
        )
        return other_result, own_result

    (_, rejected), (success, updated) = asyncio.run(update())
    assert rejected == {"error": f"Trigger {other.id} not found"}
    assert upstream.triggers.list_triggers(agent_name="Agent B") == [other]
    assert success and updated["status"] == "paused"
    [paused] = upstream.triggers.list_triggers(agent_name="Agent A")
    assert (paused.id, paused.status) == (own.id, "paused")


def test_upstream_dispatch_counter_includes_rejected_tool_call(upstream, monkeypatch):
    tool_replies = stub_llm(
        monkeypatch,
        upstream.interaction,
        "send_message_to_agent",
        {"agent_name": "Ottawa lease"},
        "I couldn't submit that request.",
    )
    dispatch = AsyncMock()
    monkeypatch.setattr(upstream.tools._EXECUTION_BATCH_MANAGER, "execute_agent", dispatch)

    runtime = upstream.interaction.InteractionAgentRuntime()
    result = asyncio.run(runtime.execute("Check my lease."))
    [rejected] = tool_replies
    assert rejected["status"] == "error"
    assert "Missing required arguments" in rejected["error"]["error"]
    assert "instructions" in rejected["error"]["error"]
    dispatch.assert_not_awaited()
    upstream.roster.load()
    assert upstream.roster.get_agents() == []
    assert result.success
    # UPSTREAM BUG: fixed in commit 2
    assert result.execution_agents_used == 1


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
