import asyncio
import importlib
import json
from unittest.mock import patch

import pytest

from evals.live import estimate, live_markdown, run_case, run_matrix, summarize
from evals.offline import FIXTURES as ORIGINAL_FIXTURES
from evals.run import _live_run_label, _select_cases
from evals.sandbox import load_version, seed_world
from evals.search_rescue import FIXTURES, rescue_world, roster_names, target_for, validate_search_setup


def load_cases():
    return json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]


def test_every_hidden_target_is_searchable_by_paraphrase_in_actual_directory(tmp_path):
    with load_version("fix", tmp_path, "fixture-model") as lab:
        directory = importlib.import_module("server.agents.interaction_agent.agent_directory")
        for case in load_cases():
            for size in (10, 100, 500):
                world = rescue_world(case, size)
                seed_world(lab, world)
                target = target_for(case)
                [prompt] = lab.prompt_agent.prepare_message_with_history(case["request"], "")
                names = roster_names(prompt["content"])
                assert len(names) == 8
                assert len(world["agents"]) == size
                assert target not in names
                solving = validate_search_setup(case, world)
                if target is None:
                    assert directory.search_agents(case["reformulations"][0]) == {"agents": [], "cursor": None}
                    continue
                assert solving
                ranked = directory._rank(case["request"])
                assert any(
                    candidate.entry.name in names and candidate.entry.last_dispatch_at and not candidate.matched
                    for candidate in ranked
                )
                assert not next(candidate for candidate in ranked if candidate.entry.name == target).matched
                if case["expected"]["action"] == "find_thread":
                    lookalikes = {agent["name"] for agent in world["agents"][1:3]}
                    assert lookalikes <= set(names)
                    first_page = directory.search_agents(case["request"])["agents"]
                    assert lookalikes <= {agent["name"] for agent in first_page}


def test_visible_target_fails_rescue_setup_through_actual_prompt(tmp_path):
    case = load_cases()[0]
    visible = '<active_agents><agent name="Studio checklist" /></active_agents>'
    with load_version("fix", tmp_path, "fixture-model") as lab:
        with patch.object(lab.prompt_agent, "select_agents", return_value=visible):
            with pytest.raises(ValueError, match="invalid search-rescue setup.*Studio checklist.*visible"):
                asyncio.run(run_case(lab, case, 10, 1))


@pytest.mark.parametrize(
    ("defect", "reason"),
    [
        ("unfindable", "no reformulation returns the expected evidence"),
        ("duplicate", "duplicate reminder text"),
        ("overlap", "request shares content words"),
    ],
)
def test_invalid_search_world_fails_before_model(tmp_path, defect, reason):
    case = load_cases()[0]
    if defect == "unfindable":
        case["reformulations"] = ["supernova"]
    elif defect == "duplicate":
        case["world"]["reminders"][1]["payload"] = case["world"]["reminders"][0]["payload"]
    else:
        case["request"] = "Pause the kiln alarm."
    with load_version("fix", tmp_path, "fixture-model") as lab:
        with pytest.raises(ValueError, match=reason):
            asyncio.run(run_case(lab, case, 100, 1))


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
            assert bool(score["solving_reformulations"]) == bool(target)
            assert score["action_met"] and score["sqlite_state_matches"]
            assert row["outcome"]
        else:
            assert score["upstream_target_withheld"] == (bool(target) and row["version"] == "upstream")
            assert score["expected_agent_found"] is (False if target else None)

    ambiguous = scores["rescue_two_dentists", 10, "fix"]
    page = next(page for page in ambiguous["pages"] if any(row["name"] == ambiguous["target"] for row in page["agents"]))
    [owner] = [row for row in page["agents"] if row["name"] == ambiguous["target"]]
    assert owner["matching_reminders"] == 2
    assert {"Dentist with Dr. Kim", "Dentist with Dr. Lee"} == {owner["reminder"], owner["other_reminder"]}
    assert scores["rescue_new_wind_permit", 10, "fix"]["pages"] == [{"agents": [], "cursor": None}]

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
    assert _select_cases(["search_rescue_blind"], original, rescues) == []


def test_run_labels_isolate_case_sets_and_other_run_configurations():
    original = json.loads(ORIGINAL_FIXTURES.read_text(encoding="utf-8"))["cases"]
    rescues = load_cases()
    versions, sizes = ("upstream", "last8", "fix"), (100, 500)
    rescue = _live_run_label(["search_rescue"], rescues, "model", versions, sizes, 3)
    assert rescue.startswith("search_rescue-")
    assert _live_run_label(["search_rescue"], rescues, "model", versions, sizes, 3) == rescue
    assert _live_run_label(["search_rescue"], rescues, "model", versions, sizes, 1) != rescue
    assert _live_run_label(["search_rescue"], rescues, "other", versions, sizes, 3) != rescue
    assert _live_run_label(["search_rescue"], rescues, "model", versions, (10,), 3) != rescue
    original_label = _live_run_label(["all"], original, "model", versions, sizes, 3)
    assert original_label.startswith("all-")
    assert original_label != rescue
