import importlib
import json

import pytest

from evals.run import _select_cases
from evals.sandbox import load_version, seed_world
from evals.search_rescue import BLIND_FIXTURES, rescue_world, roster_names, target_for, validate_search_setup


def blind_cases():
    return json.loads(BLIND_FIXTURES.read_text(encoding="utf-8"))["cases"]


def test_blind_case_group_selects_only_the_blind_fixture():
    cases = blind_cases()
    selected = _select_cases(["search_rescue_blind"], [], [], [], cases)
    assert [case["case_id"] for case in selected] == [case["case_id"] for case in cases]


@pytest.mark.parametrize("size", [100, 500])
def test_blind_rescue_cases_have_hidden_targets_and_literal_decoys(tmp_path, size):
    cases = blind_cases()
    assert len({case["case_id"] for case in cases}) == len(cases) == 6
    assert sum(case["expected"]["action"] == "clarify" for case in cases) == 1
    assert sum(case.get("positive_control", False) for case in cases) == 1
    assert sum(case["expected"]["action"] == "reuse" and not case.get("positive_control") for case in cases) == 4

    with load_version("fix", tmp_path, "fixture-model") as lab:
        directory = importlib.import_module("server.agents.interaction_agent.agent_directory")
        for case in cases:
            world = rescue_world(case, size)
            seed_world(lab, world)
            [prompt] = lab.prompt_agent.prepare_message_with_history(case["request"], "")
            target = target_for(case)
            assert target not in roster_names(prompt["content"]), case["case_id"]
            literal = directory.search_agents(case["request"])["agents"]
            decoy_reminders = {
                reminder["payload"] for reminder in case["world"]["reminders"] if reminder["owner"] != target
            }
            assert {entry.get("reminder") for entry in literal} & decoy_reminders, case["case_id"]
            assert target not in {entry["name"] for entry in literal}
            assert validate_search_setup(case, world)
            if case.get("positive_control"):
                [first] = directory.search_agents(case["reformulations"][0])["agents"]
                assert first["name"] == target and first["matching_reminders"] == 1
