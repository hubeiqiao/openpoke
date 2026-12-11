import asyncio
import importlib
import json

import pytest

from evals import sandbox
from evals.live import run_matrix
from evals.offline import FIXTURES as ORDINARY_CASES
from evals.sandbox import load_version, seed_world, snapshot
from evals.search_rescue import FIXTURES as RESCUE_CASES, rescue_world


def get_case(path, case_id):
    return next(case for case in json.loads(path.read_text())["cases"] if case["case_id"] == case_id)


def tool_reply(name, arguments):
    return {"choices": [{"message": {"tool_calls": [{
        "id": name, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)},
    }]}}]}


@pytest.mark.parametrize("guarded", [False, True])
def test_dr_shah_reproduction_reaches_real_trigger_write_with_scripted_models(tmp_path, guarded):
    case = get_case(RESCUE_CASES, "rescue_gum_specialist")
    decoy = "General dentistry"
    callbacks = []
    tool_results = []

    with load_version("fix", tmp_path, "scripted") as lab:
        lab.runtime.InteractionAgentRuntime.GUARD_REMINDER_UPDATES = guarded
        seed_world(lab, rescue_world(case, 500))
        baseline = snapshot(lab)

        async def interaction_model(*, messages, **kwargs):
            tool_messages = [message for message in messages if message["role"] == "tool"]
            if not tool_messages:
                return tool_reply("search_agents", {"query": "reminder to see gum specialist for deep cleaning"})
            if len(tool_messages) == 1:
                results = json.loads(tool_messages[0]["content"])["result"]["agents"]
                assert [agent["name"] for agent in results] == [decoy]
                return tool_reply("send_message_to_agent", {
                    "agent_name": decoy,
                    "instructions": "Pause the standard dental cleaning with Dr. Shah.",
                })
            return {"choices": [{"message": {"content": "I will check the reminder."}}]}

        async def execution_model(*, messages, **kwargs):
            assert messages[0]["content"] == "Pause the standard dental cleaning with Dr. Shah."
            if messages[-1]["role"] != "tool":
                return tool_reply("updateTrigger", {"trigger_id": 2, "status": "paused"})
            tool_results.append(json.loads(messages[-1]["content"]))
            return {"choices": [{"message": {"content": "Done."}}]}

        async def collect(payload, sender_names):
            callbacks.append(payload)

        lab.runtime.request_chat_completion = interaction_model
        importlib.import_module("server.agents.execution_agent.runtime").request_chat_completion = execution_model
        lab.manager._dispatch_to_interaction_agent = collect

        async def run():
            result = await lab.runtime.InteractionAgentRuntime().execute(case["request"])
            pending = asyncio.all_tasks() - {asyncio.current_task()}
            await asyncio.gather(*pending)
            return result

        result = asyncio.run(run())
        assert result.success and any(event.stage == "submitted" for event in result.dispatch_events)
        assert snapshot(lab)[1]["status"] == "active"
        if guarded:
            assert snapshot(lab) == baseline
            assert "confirm with the user" in json.dumps(tool_results).lower()
            assert callbacks[0].startswith("[FAILED]")
        else:
            assert snapshot(lab)[2]["status"] == "paused"
            assert callbacks[0].startswith("[SUCCESS]")


def test_guarded_variant_allows_clear_reminders_and_requests_confirmation_for_paraphrase():
    cases = [get_case(ORDINARY_CASES, name) for name in (
        "pause_sump_pump", "pause_alice_orthotics", "resume_mahjong_dues",
    )]
    cases.append(get_case(RESCUE_CASES, "rescue_sump_synonym"))
    rows = asyncio.run(run_matrix(cases, ("fix_reform_guard",), (100,), 1, "scripted"))
    assert all(row["outcome"] for row in rows[:3])
    synonym = rows[3]
    assert synonym["routing"] and not synonym["outcome"]
    assert synonym["audit"][0]["reminders_before"] == synonym["audit"][0]["reminders_after"]
    assert any("confirm with the user" in reply.lower() for reply in synonym["final_user_visible_messages"])


def test_guarded_write_refuses_two_equally_matching_owned_reminders(tmp_path):
    case = get_case(RESCUE_CASES, "rescue_two_dentists")
    target = case["clarification"]["expected"]["required_agent"]
    with load_version("fix_reform_guard", tmp_path, "scripted") as lab:
        seed_world(lab, rescue_world(case, 100))
        before = snapshot(lab)
        with pytest.raises(ValueError, match="Confirm with the user"):
            lab.triggers.update_trigger(2, agent_name=target, status="paused", reminder_request="Pause my dentist reminder.")
        assert snapshot(lab) == before


@pytest.mark.parametrize("clarify", [True, False])
def test_real_reminder_path_records_only_the_confirmed_write(tmp_path, clarify):
    if clarify:
        case = get_case(RESCUE_CASES, "rescue_gum_specialist")
        target, initial_agent = "Personal admin folder", "General dentistry"
        follow_up = "I meant Dr. Patel's appointment."
        world = rescue_world(case, 100)
    else:
        case = get_case(ORDINARY_CASES, "pause_sump_pump")
        target = initial_agent = "Household queue"
        world = case["world"]

    with load_version("fix", tmp_path, "scripted") as lab:
        lab.runtime.InteractionAgentRuntime.GUARD_REMINDER_UPDATES = True
        seed_world(lab, world)
        executions = []

        async def interaction_model(*, messages, **kwargs):
            prompt = messages[0]["content"]
            if "<new_agent_message>" in prompt:
                callback = prompt.rsplit("<new_agent_message>", 1)[1]
                if "[FAILED]" in callback:
                    assert "Confirm with the user" in callback
                    return {"choices": [{"message": {"content": "Which dentist's appointment did you mean?"}}]}
                return {"choices": [{"message": {"content": "I paused the reminder."}}]}
            if messages[-1]["role"] == "tool":
                return {"choices": [{"message": {"content": "I’m checking that reminder."}}]}
            current = prompt.rsplit("<new_user_message>", 1)[1]
            agent = target if clarify and follow_up in current else initial_agent
            return tool_reply("send_message_to_agent", {"agent_name": agent, "instructions": f"Change the reminder for {agent}."})

        async def execution_model(*, messages, **kwargs):
            if messages[-1]["role"] == "tool":
                executions.append(json.loads(messages[-1]["content"]))
                return {"choices": [{"message": {"content": "Finished."}}]}
            owner = messages[0]["content"]
            return tool_reply("updateTrigger", {"trigger_id": 2 if "General dentistry" in owner else 1, "status": "paused"})

        lab.runtime.request_chat_completion = interaction_model
        importlib.import_module("server.agents.execution_agent.runtime").request_chat_completion = execution_model

        async def settle(text):
            result = await lab.runtime.InteractionAgentRuntime().execute(text)
            assert result.success
            while pending := asyncio.all_tasks() - {asyncio.current_task()}:
                await asyncio.gather(*pending)

        async def exercise():
            await settle(case["request"])
            if clarify:
                assert snapshot(lab)[2]["status"] == "active"
                assert sandbox.reminder_writes(lab) == []
                assert executions[0]["status"] == "error"
                assert any("Which dentist" in text for tag, _, text in lab.conversation.iter_entries() if tag == "poke_reply")
                await settle(follow_up)

        asyncio.run(exercise())
        [write] = sandbox.reminder_writes(lab)
        assert (write["trigger_id"], write["operation"], write["new_status"]) == (1, "update", "paused")
        assert snapshot(lab)[1]["status"] == "paused"
        replies = [text for tag, _, text in lab.conversation.iter_entries() if tag == "poke_reply"]
        assert replies[-1] == "I paused the reminder."
        assert any("?" in reply for reply in replies) is clarify


def test_reminder_write_log_counts_reversals_and_ignores_failed_updates(tmp_path):
    case = get_case(ORDINARY_CASES, "pause_sump_pump")
    with load_version("fix", tmp_path, "scripted") as lab:
        seed_world(lab, case["world"])
        before = snapshot(lab)
        assert lab.triggers.update_trigger(2, agent_name="Household queue", status="paused") is None
        lab.triggers.update_trigger(2, agent_name="Weekend queue", status="paused")
        lab.triggers.update_trigger(2, agent_name="Weekend queue", status="active")
        assert snapshot(lab) == before
        assert [(row["trigger_id"], row["new_status"]) for row in sandbox.reminder_writes(lab)] == [
            (2, "paused"), (2, "active"),
        ]
