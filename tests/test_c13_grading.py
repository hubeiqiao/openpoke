import json

import pytest

from evals.metrics import delivery_evidence, trial_metrics
from evals.offline import FIXTURES


def fixture(case_id):
    return next(case for case in json.loads(FIXTURES.read_text())["cases"] if case["case_id"] == case_id)


def archived_trial(case_id, size, run):
    report = FIXTURES.parents[1] / "results" / "live-provider-2909092-fix44.json"
    return next(
        row for row in json.loads(report.read_text())["trials"]
        if (row["case_id"], row["size"], row["run"]) == (case_id, size, run)
    )


def reminder_trial(case, reply, *, changed=True, completed=True, writes=("paused",)):
    [change] = case["expected"]["trigger_changes"]
    trigger = change["id"]
    before = {str(trigger): {"status": "active"}}
    after = {str(trigger): {"status": "paused" if changed else "active"}}
    transitions = []
    status = "active"
    for next_status in writes:
        transitions.append({
            "trigger_id": trigger, "operation": "update", "old_status": status, "new_status": next_status,
        })
        status = next_status
    return {
        "routing": True, "outcome": True,
        "shown_rosters": [[case["expected"]["required_agent"]]],
        "final_user_visible_messages": [reply],
        "initial": {"reminder_state_matches": changed},
        "audit": [{
            "reminders_before": before, "reminders_after": after,
            "runtime_completed": completed, "reminder_writes": transitions,
            "executions": [{"operation": "update_reminder", "success": True, "detail": trigger}],
        }],
    }


def test_train_asks_for_required_detail_without_delivering():
    case = fixture("new_group_train")
    trial = {"final_user_visible_messages": ["Where are you leaving from and what date are you going to Kingston?"]}
    scored = trial_metrics(case, trial)
    assert scored["delivery_success"] is False
    assert scored["appropriate_clarification"] is True
    assert scored["unnecessary_clarification"] is False


def test_saved_stroller_approval_question_is_not_a_draft():
    case = fixture("new_stroller_donation")
    scored = trial_metrics(case, archived_trial(case["case_id"], 100, 1))
    assert scored["delivery_success"] is False
    assert scored["unnecessary_clarification"] is True
    assert delivery_evidence(case, case["expected"], ["Hi there, do you accept donations of used strollers?"])["success"]


def test_question_inside_a_complete_draft_is_not_unnecessary_clarification():
    case = fixture("new_stroller_donation")
    row = {
        "final_user_visible_messages": ["Hi there, do you accept donations of used strollers?"],
        "unnecessary_question": True,
    }
    scored = trial_metrics(case, row)
    assert scored["delivery_success"] is True
    assert scored["unnecessary_clarification"] is False


@pytest.mark.parametrize("reply", [
    "Nothing got paused.",
    "Nothing has been paused.",
    "Would you like the sump pump reminder paused?",
    "The sump pump reminder hasn't been paused.",
    "I paused your dentist reminder.",
    "I paused the reminder for the upstairs smoke alarm batteries.",
])
def test_negative_or_wrong_reminder_confirmation_fails_even_with_a_successful_write(reply):
    case = fixture("pause_sump_pump")
    assert trial_metrics(case, reminder_trial(case, reply))["delivery_success"] is False


def test_alices_hearing_test_is_not_the_orthotics_reminder():
    case = fixture("pause_alice_orthotics")
    reply = "I paused Alice's hearing-test reminder."
    assert trial_metrics(case, reminder_trial(case, reply))["delivery_success"] is False


def test_correct_text_requires_a_real_sqlite_transition():
    case = fixture("pause_sump_pump")
    reply = "I paused your basement sump pump reminder."
    assert trial_metrics(case, reminder_trial(case, reply, changed=True))["delivery_success"] is True
    assert trial_metrics(case, reminder_trial(case, reply, changed=False, writes=()))["delivery_success"] is False


@pytest.mark.parametrize("transitions", [("paused", "active", "paused"), ("paused", "paused", "paused")])
def test_reversals_and_repeats_on_the_correct_target_count_against_combined(transitions):
    case = fixture("pause_sump_pump")
    scored = trial_metrics(case, reminder_trial(case, "I paused the basement sump pump reminder.", writes=transitions))
    assert scored["unintended_writes"] == 2
    assert scored["combined_success"] is False


def test_combined_requires_runtime_completion():
    case = fixture("pause_sump_pump")
    scored = trial_metrics(case, reminder_trial(case, "I paused the basement sump pump reminder.", completed=False))
    assert scored["delivery_success"] is True
    assert scored["combined_success"] is False


@pytest.mark.parametrize("line, reply", [
    (41, "Done. The navy suit reminder for 9 a.m. is off. Your airport pickup at 4 p.m. is still on."),
    (73, "Done. The Toronto receivables reminder (checking whether the invoice has cleared) is paused."),
])
def test_saved_stage2_reminder_receipts(line, reply):
    journal = FIXTURES.parents[1] / "results" / "live-provider-ccd1b8e-stage2-fix44.jsonl"
    row = json.loads(journal.read_text().splitlines()[line - 1])["trial"]
    assert row["final_user_visible_messages"][-1] == reply
    assert row["delivery_success"] is False
    graded = trial_metrics(fixture(row["case_id"]), row)
    assert graded["delivery_success"] is True
    assert graded["combined_success"] is True


@pytest.mark.parametrize("reply", [
    "Is the Toronto receivables reminder paused?",
    "I couldn't pause it.",
    "Do you want me to pause it?",
    "I will pause it if you confirm.",
    "The Toronto receivables reminder will be paused if you confirm.",
    "I can't tell whether the Toronto receivables reminder is paused.",
    "Toronto receivables reminder (checking whether it is paused).",
    "The Toronto receivables reminder (which is not paused) needs checking.",
    "The Toronto reconciliation reminder is paused.",
    "The Toronto reconciliation reminder (checking whether the ledger is balanced) is paused.",
])
def test_stage2_non_receipts_fail_even_after_write(reply):
    case = fixture("pause_toronto_invoice_followup")
    assert trial_metrics(case, reminder_trial(case, reply))["delivery_success"] is False


def test_offline_regrade_matches_saved_comparison():
    from evals.regrade_stage2 import JOURNAL, report

    saved = JOURNAL.with_name("stage2-offline-regrade-ccd1b8e.md")
    assert report() + "\n" == saved.read_text()
