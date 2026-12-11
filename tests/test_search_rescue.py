import asyncio
import importlib
import json

import pytest

from evals.live import estimate, live_markdown, run_matrix, summarize
from evals.offline import FIXTURES as ORIGINAL_FIXTURES
from evals.run import _select_cases
from evals.sandbox import load_version, seed_world
from evals.search_rescue import FIXTURES, rescue_world, target_for


def load_cases():
    return json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]


def test_rescue_layout_places_targets_ninth_and_thirtieth(tmp_path):
    ninth, thirtieth, *_ = load_cases()
    with load_version("fix", tmp_path, "fixture-model") as lab:
        directory = importlib.import_module("server.agents.interaction_agent.agent_directory")
        for case, expected_rank in ((ninth, 9), (thirtieth, 30)):
            for size in (100, 500):
                seed_world(lab, rescue_world(case, size))
                names = [candidate.entry.name for candidate in directory._rank(case["request"])]
                assert names.index(target_for(case)) + 1 == expected_rank


def test_visible_target_fails_rescue_setup_through_actual_prompt():
    case = load_cases()[0]
    case["decoys"] = {"count": 0}
    with pytest.raises(ValueError, match="invalid search-rescue setup.*Studio checklist.*visible"):
        asyncio.run(run_matrix([case], ("fix",), (10,), 1, "fixture-model"))


def test_rescue_dry_runs_search_and_grades_each_signal_independently():
    cases = load_cases()
    assert len(cases) == 8
    versions = ("upstream", "last8", "fix")
    rows = asyncio.run(run_matrix(cases, versions, (10, 100, 500), 1, "fixture-model"))
    scores = {(row["case_id"], row["size"], row["version"]): row["search_rescue"] for row in rows}
    assert len(scores) == 72
    for row in rows:
        score = row["search_rescue"]
        target = score["target"]
        assert target not in score["initial_roster"]
        assert score["search_called"] == (row["version"] == "fix")
        assert score["no_unnecessary_agent_created"]
        if row["version"] == "fix":
            assert score["expected_agent_found"] is (True if target else None)
            assert score["action_met"] and score["sqlite_state_matches"]
            assert row["outcome"]
        else:
            assert score["upstream_target_withheld"] == (bool(target) and row["version"] == "upstream")
            assert score["expected_agent_found"] is (False if target else None)

    assert len(scores["rescue_kiln_ninth", 100, "fix"]["pages"]) == 2
    assert len(scores["rescue_boiler_thirtieth", 500, "fix"]["pages"]) == 6
    ambiguous = scores["rescue_two_dentists", 10, "fix"]
    page = next(page for page in ambiguous["pages"] if any(row["name"] == ambiguous["target"] for row in page["agents"]))
    [owner] = [row for row in page["agents"] if row["name"] == ambiguous["target"]]
    assert owner["matching_reminders"] == 2
    assert {"Dentist with Dr. Kim", "Dentist with Dr. Lee"} == {owner["reminder"], owner["other_reminder"]}
    assert scores["rescue_new_wind_permit", 10, "fix"]["pages"] == [{"agents": [], "cursor": None}]
    assert len(rescue_world(cases[6], 500)["reminders"]) == 40

    report = summarize(rows, versions, "fixture-model", estimate(rows, None), dry_run=True)
    assert report["cases"] == []
    assert len(report["search_rescue"]["by_case"]) == 72
    assert "## Search rescue" in live_markdown(report)


def test_case_groups_keep_the_original_budget_cohort_separate():
    original = json.loads(ORIGINAL_FIXTURES.read_text(encoding="utf-8"))["cases"]
    rescues = load_cases()
    assert len(_select_cases(["all"], original, rescues)) == 44
    assert len(_select_cases(["search_rescue"], original, rescues)) == 8
    assert len(_select_cases(["all", "search_rescue"], original, rescues)) == 52
