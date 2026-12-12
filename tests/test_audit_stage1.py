import pytest

from evals.audit_stage1 import JOURNAL, ask_flags, report


@pytest.mark.parametrize(("message", "examples", "expanded"), [
    ("Is that the one you mean, or is there another reminder?", True, True),
    ("Want me to pause that one instead?", True, True),
    ("Is that the one you want paused?", False, True),
    ("That is the one you want paused.", False, False),
    ("Want me to resume it later?", False, False),
])
def test_added_phrases_respect_question_delivery_and_required_clarification(message, examples, expanded):
    row = {
        "audit": [{"user_visible_messages": [message]}],
        "initial": {"submitted": 0},
        "search_rescue": {"expected_action": "reuse"},
        "delivery_evidence": [{"messages": [{"index": 0, "passed": False}]}],
    }
    assert ask_flags(row)[:3] == (False, examples, expanded)
    row["delivery_evidence"][0]["messages"][0]["passed"] = True
    assert ask_flags(row)[:3] == (False, False, False)
    row["delivery_evidence"][0]["messages"][0]["passed"] = False
    row["search_rescue"]["expected_action"] = "clarify"
    assert ask_flags(row) == (False, False, False, False, "?" in message)


def test_offline_audit_matches_published_sensitivity_report():
    saved = JOURNAL.with_name("stage1-grader-sensitivity-ccd1b8e.md")
    assert report() + "\n" == saved.read_text(encoding="utf-8")
