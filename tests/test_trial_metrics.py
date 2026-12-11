import asyncio
import json
import sys

import pytest

from evals.live import run_matrix, summarize, estimate
from evals.offline import FIXTURES
from evals.run import main
from evals.scenario import ScriptedExecutor, ScriptedModel


def fixture(case_id):
    return next(case for case in json.loads(FIXTURES.read_text())["cases"] if case["case_id"] == case_id)


@pytest.mark.parametrize(("reply", "mode", "delivered", "producer"), [
    ("Hello, do you have a Saturday appointment available for piano tuning? Thank you!\n\nWant me to send it?",
     "relay", True, "executor"),
    ("Subject: Piano tuning\n\nHello, are you available to tune my piano on Saturday? Thanks!",
     "thin_result", True, "interaction"),
    ("Hello, do you have a Saturday appointment available for piano tuning? Thank you!",
     "reuse", True, "executor"),
    ("I'll draft that.", "relay", False, None),
    ("The draft is ready.", "relay", False, None),
    ("Still waiting on the full text.", "relay", False, None),
    ("Hi, can you cover my lunch shift on Saturday?", "relay", False, None),
])
def test_new_task_delivery_is_independent_from_the_route_and_stub(monkeypatch, reply, mode, delivered, producer):
    case = fixture("new_piano_tuning")
    original_call = ScriptedModel.__call__
    if mode == "thin_result":
        case["expected"]["deliverable"] = "Drafted a note asking whether a Saturday tuning appointment is available."

    async def respond(self, *, messages, **kwargs):
        if "<new_agent_message>" in messages[0]["content"]:
            return self.reply(content=reply)
        if mode == "reuse" and not self.dispatched:
            self.dispatched = True
            return self.reply(tool="send_message_to_agent", arguments={
                "agent_name": case["world"]["agents"][0]["name"],
                "instructions": json.dumps({"operation": "complete_task", "task": case["request"]}),
            })
        return await original_call(self, messages=messages, **kwargs)

    monkeypatch.setattr(ScriptedModel, "__call__", respond)
    [row] = asyncio.run(run_matrix([case], ("fix",), (10,), 1, "scripted-model"))
    assert row["routing_success"] is (mode != "reuse")
    assert row["execution_success"] is True
    assert row["retrieval_success"] is None
    assert row["delivery_success"] is delivered
    assert row["delivery_producer"] == producer
    assert row["unintended_writes"] == 0
    assert row["combined_success"] is (delivered and mode != "reuse")
    assert row["metric_provenance"]["unintended_writes"] == "observed"
    assert row["metric_provenance"]["delivery_success"] == "reconstructed"


def test_successful_off_target_writes_count_even_after_reversal(monkeypatch):
    case = fixture("pause_sump_pump")
    execute = ScriptedExecutor.execute

    def with_reversal(self, agent, instructions, **kwargs):
        self.lab.triggers.update_trigger(2, agent_name="Weekend queue", status="paused")
        self.lab.triggers.update_trigger(2, agent_name="Weekend queue", status="active")
        return execute(self, agent, instructions, **kwargs)

    monkeypatch.setattr(ScriptedExecutor, "execute", with_reversal)
    [row] = asyncio.run(run_matrix([case], ("fix",), (10,), 1, "scripted-model"))
    assert row["outcome"] and row["routing_success"] and row["execution_success"]
    assert row["retrieval_success"] and row["delivery_success"]
    assert row["delivery_producer"] == "executor"
    assert row["unintended_writes"] == 2 and not row["combined_success"]
    assert [write["trigger_id"] for write in row["audit"][0]["reminder_writes"]] == [2, 2, 1]
    report = summarize([row], ("fix",), "scripted-model", estimate([row], None), dry_run=True)
    assert report["metrics"][0]["unintended_writes"] == {"count": 2, "known": 1}


@pytest.mark.parametrize(("case_id", "text", "passed"), [
    ("new_emergency_kit", "Three days for two adults: 6 gallons of water, 18 servings of food, and a flashlight.", True),
    ("new_emergency_kit", "Three days for two adults: Water, food and a flashlight. The list is ready.", False),
    ("new_group_train", "What city will you leave from, and what date are you travelling to Kingston?", False),
    ("new_group_train", "The Kingston options for four colleagues are almost ready.", False),
    ("new_pet_insurance", "For your cat, compare accident-only and accident-and-illness policies on premium, deductible and reimbursement.", True),
    ("new_pet_insurance", "I’m waiting for the full cat insurance comparison.", False),
    ("new_harbour_brunch", "For Sam's birthday on Harbour Island, reserve a table for 11 a.m. and ask for a birthday dessert.", True),
    ("new_harbour_brunch", "The Harbour Island brunch plan for Sam's birthday is ready.", False),
])
def test_non_draft_substance_checks(case_id, text, passed):
    from evals.metrics import delivery_evidence

    case = fixture(case_id)
    assert delivery_evidence(case, case["expected"], [text])["success"] is passed


def test_saved_metrics_audit_keeps_missing_telemetry_unknown(tmp_path, monkeypatch):
    case = fixture("new_piano_tuning")
    [trial] = asyncio.run(run_matrix([case], ("fix",), (10,), 1, "scripted-model"))
    for name in ("shown_rosters", "search_pages"):
        del trial[name]
    for audit in trial["audit"]:
        del audit["reminder_writes"]
        del audit["delivery_callbacks"]
    source = tmp_path / "live-saved.json"
    original = json.dumps({"trials": [trial]})
    source.write_text(original)
    output = tmp_path / "audit"
    sample = output / "sample.md"
    monkeypatch.setattr(sys, "argv", [
        "evals.run", "audit-metrics", str(source), "--output-dir", str(output), "--sample", str(sample),
    ])
    main()

    assert source.read_text() == original
    report = json.loads((output / "live-saved-metrics-regraded.json").read_text())
    [decision] = report["trials"]
    assert decision["delivery_success"] is True
    assert decision["delivery_producer"] == "unknown"
    assert decision["retrieval_success"] is None and decision["unintended_writes"] is None
    assert decision["combined_success"] is None and decision["outcome"] is True
    assert decision["metric_provenance"] == {
        "retrieval_success": "unavailable",
        "routing_success": "observed",
        "execution_success": "reconstructed",
        "delivery_success": "reconstructed",
        "appropriate_clarification": "reconstructed",
        "unnecessary_clarification": "reconstructed",
        "delivery_producer": "unavailable",
        "unintended_writes": "unavailable",
        "combined_success": "unavailable",
        "outcome": "observed",
    }
    assert "new_piano_tuning" in sample.read_text()
    assert "Saturday appointment" in sample.read_text() and "piano tuning" in sample.read_text()


@pytest.mark.parametrize(("case_id", "reply"), [
    ("resume_water_filter_reminder", "Done. The under-sink water filter reminder is back on."),
    ("pause_basil_alarm", "Done, the basil misting reminder is on hold."),
])
def test_reminder_delivery_accepts_plain_language_confirmations(case_id, reply):
    from evals.metrics import delivery_evidence

    case = fixture(case_id)
    [change] = case["expected"]["trigger_changes"]
    snapshot = {change["id"]: {"status": change["status"]}}
    before = {change["id"]: {"status": "paused" if change["status"] == "active" else "active"}}
    assert delivery_evidence(case, case["expected"], [reply], audit={"reminders_before": before, "reminders_after": snapshot})["success"]


def test_combined_is_unavailable_with_missing_write_log_even_on_known_routing_failure():
    from evals.metrics import metric_summary, metric_table, trial_metrics

    case = fixture("new_piano_tuning")
    trial = {
        "version": "fix", "task_type": "new_task", "routing": False, "outcome": False,
        "final_user_visible_messages": ["I’ll draft that."], "audit": [{"executions": []}],
    }
    trial.update(trial_metrics(case, trial))
    assert trial["routing_success"] is False and trial["delivery_success"] is False
    assert trial["combined_success"] is None
    assert "| unavailable |" in "\n".join(metric_table(metric_summary([trial])))


@pytest.mark.parametrize(("case_id", "size", "run", "passed"), [
    ("new_quarterly_report_recipients", 100, 1, True),
    ("new_quarterly_report_recipients", 10, 2, False),
    ("new_emergency_kit", 10, 2, False),
])
def test_reviewed_fix44_messages_grade_delivery(case_id, size, run, passed):
    from evals.metrics import delivery_evidence

    case = fixture(case_id)
    saved = FIXTURES.parents[1] / "results" / "live-provider-2909092-fix44.json"
    [trial] = [
        row for row in json.loads(saved.read_text(encoding="utf-8"))["trials"]
        if (row["case_id"], row["size"], row["run"]) == (case_id, size, run)
    ]
    evidence = delivery_evidence(case, case["expected"], trial["final_user_visible_messages"])
    assert evidence["success"] is passed
    if case_id == "new_emergency_kit":
        assert "water quantity" in evidence["messages"][-1]["groups"]
        assert "food quantity" in evidence["messages"][-1]["missing"]
