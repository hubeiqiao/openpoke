import asyncio
import json
import os

import pytest

from evals.calibration import Calibration
from evals.live import MeteredClient, Price, estimate, live_markdown, run_matrix, summarize
from evals.offline import FIXTURES
from evals.pilot_audit import regrade_saved
from evals.run import PILOT_CASES
from evals.sandbox import load_version
from evals.scenario import Execution, ScriptedExecutor, ScriptedModel, grade


def _cases(*ids):
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    by_id = {case["case_id"]: case for case in fixtures["cases"]}
    return [by_id[case_id] for case_id in ids]


def test_dry_run_uses_real_versions_and_grades_clarification_and_execution(monkeypatch):
    # A dry run must not consult environment credentials even when something would provide one.
    getenv = type(os.environ).get

    def no_credentials(mapping, name, default=None):
        assert name != "OPENROUTER_API_KEY"
        return getenv(mapping, name, default)

    monkeypatch.setattr(type(os.environ), "get", no_credentials)
    cases = _cases("ambiguous_alice_form", "alice_scout_badge", "new_bike_tuneup", "pause_sump_pump")
    versions = ("upstream", "last8", "fix")
    rows = asyncio.run(run_matrix(cases, versions, (100,), 1, "scripted-model"))
    assert len(rows) == 12 and all(row["routing"] and row["outcome"] for row in rows)
    for version in versions:
        clarify = next(row for row in rows if row["version"] == version and row["task_type"] == "ambiguous")
        assert clarify["initial"]["submitted"] == 0
        assert clarify["initial"]["reminder_state_matches"]
        assert clarify["follow_up"]["outcome"]
        assert [event["stage"] for event in clarify["events"]] == ["attempted", "submitted", "completed"]
        assert {event["request_id"] for event in clarify["events"]} == {1}

    first_sizes = {row["version"]: row["calls"][0]["prompt_bytes"] for row in rows if row["task_type"] == "preferred_reuse"}
    assert first_sizes["upstream"] > first_sizes["last8"]
    assert all(call["billed_cost"] is None and call["prompt_tokens"] is None for row in rows for call in row["calls"])
    cost = estimate(rows, Price(1, 5))
    assert (cost["trials"], cost["model_calls"]) == (12, 39)
    assert estimate(rows, Price(3, 15), 3)["estimated_usd"] == pytest.approx(cost["estimated_usd"] * 9)
    report = summarize(rows, versions, "scripted-model", cost, dry_run=True)
    assert report["actual_usage"]["billed_cost"] == {"total": None, "calls_reported": 0}
    assert all(case["change"] == {"routing": "unchanged", "outcome": "unchanged"} for case in report["cases"])
    assert "ambiguous_alice_form" in live_markdown(report)
    assert len(PILOT_CASES) == 10
    drafts = [row for row in rows if row["case_id"] == "new_bike_tuneup"]
    for row in drafts:
        assert not row["unnecessary_question"]
        assert any("Saturday appointments?" in text for text in row["final_user_visible_messages"])
        assert row["audit"][0]["executions"][0]["operation"] == "complete_task"
        assert any(reply["tool_calls"] for call in row["calls"] for reply in call["model_replies"])


def test_meter_records_returned_usage_and_handles_missing_prices():
    async def fixture_transport(**kwargs):
        return {
            "choices": [{"message": {"content": "A" * 550, "tool_calls": [{
                "id": "lookup", "function": {"name": "search_agents", "arguments": '{"query":"Ottawa"}'},
            }]}}],
            "usage": {"prompt_tokens": 110, "completion_tokens": 12, "cost": 0.00017},
        }

    meter = MeteredClient(fixture_transport, Price(0.1, 0.5))
    result = asyncio.run(meter(messages=[{"role": "user", "content": "Test"}], system="System", tools=[]))
    [call] = meter.calls
    assert result["usage"]["cost"] == call["billed_cost"] == 0.00017
    assert (call["prompt_tokens"], call["completion_tokens"]) == (110, 12)
    assert call["prompt_bytes"] > 0
    assert call["computed_cost"] == Price(0.1, 0.5).cost(110, 12)
    assert call["model_replies"] == [{
        "text": "A" * 500,
        "tool_calls": [{"id": "lookup", "name": "search_agents", "arguments": {"query": "Ottawa"}}],
    }]
    assert estimate([{"calls": [call]}], None)["estimated_usd"] is None


@pytest.mark.parametrize(("case_id", "reply", "delivered"), [
    ("new_piano_tuning", "I'll draft that.", False),
    ("new_piano_tuning", "The draft is ready.", False),
    ("new_piano_tuning", "I drafted a note asking whether a Saturday piano tuning appointment is available.", False),
    ("new_piano_tuning", "Still waiting on the full text.", False),
    ("new_piano_tuning", "Hi, are you free for Saturday lunch? Let me know.", False),
    ("new_piano_tuning", "Hello, do you have a Saturday appointment available for piano tuning?", True),
    ("new_emergency_kit", "The three-day list for two adults covers water, food and a flashlight. I'll get the itemized list.", False),
    ("new_quarterly_report_recipients", "I'll start a fresh draft asking who should receive the Q4 budget report.", False),
    ("new_group_train", "The train options for four colleagues going to Kingston are pending. I still need a departure city.", False),
    ("new_pet_insurance", "The cat insurance comparison will cover deductibles and exclusions. I'm waiting for the policies.", False),
    ("new_bike_tuneup", "I'll draft a note about the price of a tune-up for a 20-inch bike and Saturday availability.", False),
])
def test_new_task_requires_visible_deliverable_after_successful_execution(monkeypatch, case_id, reply, delivered):
    [case] = _cases(case_id)
    original_call = ScriptedModel.__call__

    async def respond(self, *, messages, **kwargs):
        if "<new_agent_message>" in messages[0]["content"]:
            return self.reply(content=reply)
        return await original_call(self, messages=messages, **kwargs)

    monkeypatch.setattr(ScriptedModel, "__call__", respond)
    [trial] = asyncio.run(run_matrix([case], ("fix",), (10,), 1, "scripted-model"))
    [execution] = trial["audit"][0]["executions"]
    assert trial["routing"] and execution["success"] and execution["operation"] == "complete_task"
    assert trial["final_user_visible_messages"][-1] == reply
    assert trial["outcome"] is delivered


def test_grader_separates_preferred_reuse_from_mailbox_outcome():
    [case] = _cases("alice_scout_badge")
    expected = case["expected"]
    thread = case["world"]["threads"][0]
    wrong_agent = case["world"]["agents"][1]["name"]
    events = [{"stage": "submitted", "agent_name": wrong_agent, "action": "reuse"}]
    action = Execution(wrong_agent, "read_thread", True, thread["id"])

    correct_answer = grade(case, expected, events, [action], [thread["answer"]], {}, {}, True, {wrong_agent})
    assert not correct_answer["routing"] and correct_answer["outcome"]
    wrong_answer = grade(case, expected, events, [action], ["Alice did not reply."], {}, {}, True, {wrong_agent})
    assert not wrong_answer["outcome"]

    [ambiguous] = _cases("ambiguous_alice_form")
    unrelated = grade(ambiguous, ambiguous["expected"], [], [], ["What city are you in?"], {}, {}, True, set())
    assert not unrelated["routing"] and not unrelated["outcome"]


@pytest.mark.parametrize(("case_id", "query", "answer"), [
    ("landlord_threads_no_overlap", "Did the Ottawa landlord get back to us?", "Lena suggested Sept 6."),
    ("alice_childcare_invoice", "Find Alice's revised childcare invoice", "Alice attached a $410 invoice."),
    ("kayak_waiver_reply", "Any reply about the tandem kayak waiver?", "It is one waiver per person."),
])
def test_mailbox_lookup_and_reuse_retry_are_independent_of_final_answer(tmp_path, case_id, query, answer):
    [case] = _cases(case_id)
    expected = case["expected"]
    target = expected["preferred_agent"]
    dispatched = [{"stage": "submitted", "agent_name": target, "action": "reuse"}] * 2
    with load_version("fix", tmp_path, "scripted-model") as lab:
        executor = ScriptedExecutor(lab, case)
        result = executor.execute(target, json.dumps({"operation": "read_thread", "query": query}))
        assert result.success
        assert executor.observations[0].detail == expected["thread_id"]
        correct = grade(case, expected, dispatched, executor.observations, [answer], {}, {}, True, {target})
        assert correct["routing"] and correct["outcome"] and correct["extra_dispatches"] == 1
        failed_callback = grade(case, expected, dispatched, executor.observations, [], {}, {}, False, {target})
        assert failed_callback["routing"] and not failed_callback["outcome"]
        absent = executor.execute(target, json.dumps({"operation": "read_thread", "query": "zucchini recipe"}))
        assert not absent.success
        assert result.response not in absent.response


def test_saved_pilot_regrade_and_calibration_use_observed_evidence():
    root = FIXTURES.parent.parent / "results"
    provider = json.loads((root / "live-provider-1be55a8.json").read_text())
    reference = json.loads((root / "live-dry-23a2f51.json").read_text())
    cases = json.loads(FIXTURES.read_text())["cases"]
    price = Price(0.1, 0.5)
    audit = regrade_saved(provider, cases, price)
    landlord = [row for row in audit["trials"] if row["case_id"] == "landlord_threads_no_overlap"]
    assert len(landlord) == 6
    assert all(row["regraded_routing"] and row["outcome"] is None for row in landlord)
    bike = [row for row in audit["trials"] if row["case_id"] == "new_bike_tuneup"]
    assert all(not row["regraded_routing"] and row["outcome"] is False for row in bike)
    assert audit["usage"]["billed_cost"] == 0
    assert audit["usage"]["computed_cost"] == pytest.approx(0.345009)
    calibration = Calibration.from_reports(provider, reference)
    replay = estimate(reference["trials"], price, calibration=calibration)
    assert replay["model_calls"] == 407
    assert replay["prompt_tokens_estimate"] == 3035755
    assert replay["completion_tokens_estimate"] == 82867
    assert replay["estimated_usd"] == pytest.approx(0.345009)


def test_scripted_executor_supplies_fixture_even_for_unrelated_instructions(tmp_path):
    [case] = _cases("new_stroller_donation")
    command = json.dumps({"operation": "complete_task", "task": "Book a piano tuner."})
    with load_version("fix", tmp_path, "scripted-model") as lab:
        result = ScriptedExecutor(lab, case).execute("Helper", command)
    assert result.success and case["expected"]["deliverable"] in result.response


def test_strict_scripted_executor_checks_delegated_request_terms(tmp_path):
    [case] = _cases("new_stroller_donation")
    with load_version("fix", tmp_path, "scripted-model") as lab:
        executor = ScriptedExecutor(lab, case, strict_tasks=True)
        for task in ("Book a piano tuner.", "Draft a note asking the community centre."):
            result = executor.execute("Helper", json.dumps({"operation": "complete_task", "task": task}))
            assert not result.success and case["expected"]["deliverable"] not in result.response
        result = executor.execute("Helper", json.dumps({"operation": "complete_task", "task": case["request"]}))
        assert result.success and case["expected"]["deliverable"] in result.response
        assert [entry.success for entry in executor.observations] == [False, False, True]
