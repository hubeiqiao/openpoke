import json
from collections import Counter
from itertools import product

from evals.offline import FIXTURES, K_VALUES, ROSTER_SIZES, evaluate, padded_world, positions_for_size
from evals.selectors import SELECTORS, evidence_first, evidence_first_no_evidence


def test_offline_sweep_covers_every_case_and_counts_only_designated_targets():
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    cases = {case["case_id"]: case for case in fixtures["cases"]}
    report = evaluate("test-source")
    assert report["fixture_version"] == fixtures["version"] == 3
    assert Counter(case["task_type"] for case in fixtures["cases"]) == {
        "required_reuse": 11, "preferred_reuse": 11, "new_task": 11, "ambiguous": 11,
    }

    expected = set(product(cases, ROSTER_SIZES, SELECTORS, K_VALUES))
    rows = report["by_case"]
    assert len(rows) == len(expected)
    assert {(row["case_id"], row["size"], row["selector"], row["k"]) for row in rows} == expected

    for row in rows:
        positions = positions_for_size(row["size"])
        assert row["trials"] == len(positions)
        if cases[row["case_id"]]["task_type"] in {"new_task", "ambiguous"}:
            assert row["hits"] == row["targets"] == 0
            assert row["missed_positions"] == []
        else:
            assert row["targets"] == len(positions)
            if row["selector"] == "upstream_full":
                assert row["hits"] == row["targets"]
            elif row["selector"] == "last_k_created":
                assert "last" not in row["missed_positions"]
                if row["size"] > row["k"]:
                    assert "first" in row["missed_positions"]


def test_ottawa_paraphrase_depends_on_purpose_when_no_name_words_overlap():
    case = next(
        case for case in json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
        if case["case_id"] == "ottawa_landlord_reply"
    )
    name = case["expected"]["preferred_agent"]
    world = padded_world(case["world"], 50, name, "first")
    assert name in evidence_first(world, case["request"], [], 4, 2048)
    assert name in evidence_first_no_evidence(world, case["request"], [], 4, 2048)
    names_only = {
        "agents": [dict(agent, first_instruction="") for agent in world["agents"]],
        "reminders": [],
    }
    assert name not in evidence_first(names_only, case["request"], [], 4, 2048)


def test_stub_executor_resolves_paraphrased_reminder_like_a_real_agent():
    from types import SimpleNamespace
    from evals.scenario import _closest_reminders

    rows = [SimpleNamespace(id=1, payload="Pay mahjong club dues"),
            SimpleNamespace(id=2, payload="Renew library card")]
    assert [r.id for r in _closest_reminders(rows, "mahjong dues payment")] == [1]
    assert _closest_reminders(rows, "dentist") == []


def test_stub_executor_acts_on_sole_owned_reminder_without_word_overlap():
    from types import SimpleNamespace
    from evals.scenario import _closest_reminders

    only = [SimpleNamespace(id=1, payload="Check when to arrive")]
    assert [r.id for r in _closest_reminders(only, "orchard shift")] == [1]
    two = only + [SimpleNamespace(id=2, payload="Bring gloves")]
    assert _closest_reminders(two, "orchard shift") == []
