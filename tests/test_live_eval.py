import asyncio
import json
import os

from evals.live import MeteredClient, Price, estimate, live_markdown, run_matrix, summarize
from evals.offline import FIXTURES
from evals.run import PILOT_CASES
from evals.scenario import Execution, grade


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
    assert all(call["cost"] is None and call["prompt_tokens"] is None for row in rows for call in row["calls"])
    cost = estimate(rows, Price(1, 5))
    assert (cost["trials"], cost["model_calls"]) == (12, 39)
    assert estimate(rows, Price(3, 15), 3)["estimated_usd"] == cost["estimated_usd"] * 9
    report = summarize(rows, versions, "scripted-model", cost, dry_run=True)
    assert report["actual_usage"]["cost"] == {"total": None, "calls_reported": 0}
    assert all(case["change"] == {"routing": "unchanged", "outcome": "unchanged"} for case in report["cases"])
    assert "ambiguous_alice_form" in live_markdown(report)
    assert len(PILOT_CASES) == 10


def test_meter_records_returned_usage_and_handles_missing_prices():
    async def fixture_transport(**kwargs):
        return {
            "choices": [{"message": {"content": "An answer."}}],
            "usage": {"prompt_tokens": 110, "completion_tokens": 12, "cost": 0.00017},
        }

    meter = MeteredClient(fixture_transport)
    result = asyncio.run(meter(messages=[{"role": "user", "content": "Test"}], system="System", tools=[]))
    [call] = meter.calls
    assert result["usage"]["cost"] == call["cost"] == 0.00017
    assert (call["prompt_tokens"], call["completion_tokens"]) == (110, 12)
    assert call["prompt_bytes"] > 0
    assert estimate([{"calls": [call]}], None)["estimated_usd"] is None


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
