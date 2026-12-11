import json
from collections import defaultdict

from evals.experiments import evaluate_experiments, trials_for_case
from evals.offline import FIXTURES, result_json
from evals.selectors import _ranking, measure_selection


def test_experiment_controls_and_lists_known_misses():
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    reminder = next(case for case in fixtures["cases"] if case["case_id"] == "pause_sump_pump")
    paraphrase = next(case for case in fixtures["cases"] if case["case_id"] == "landlord_threads_no_overlap")
    grouped = defaultdict(list)
    for trial in trials_for_case(reminder):
        grouped[trial.experiment].append(trial)

    assert {len(trial.world["reminders"]) for trial in grouped["A"]} == {2}
    assert sorted({len(trial.world["agents"]) for trial in grouped["A"]}) == [2, 10, 50, 100, 500]
    assert all(trial.world["agents"] == grouped["B"][0].world["agents"] for trial in grouped["B"])
    assert [len(trial.world["reminders"]) for trial in grouped["B"]] == [2, 10, 50, 100, 500]
    assert len({trial.query for trial in grouped["C"]}) == 1
    assert all(trial.world == grouped["C"][0].world for trial in grouped["C"])
    assert grouped["D"][0].world["reminders"] == grouped["D"][1].world["reminders"]
    assert grouped["D"][0].world["agents"] != grouped["D"][1].world["agents"]
    target = reminder["expected"]["required_agent"]
    assert [
        [agent["name"] for agent in trial.world["agents"]].index(target)
        for trial in grouped["E"]
    ] == [0, 249, 499]

    report = evaluate_experiments("test", {"version": 2, "cases": [reminder, paraphrase]})
    assert json.loads(result_json(report))["cases"] == 2
    misses = {(row["experiment"], row["level"], row["selector"], row["k"], row["position"], case)
              for row in report["misses"] for case in row["case_ids"]}
    assert ("A", "500", "evidence_first_no_evidence", 8, "first", reminder["case_id"]) in misses
    assert ("A", "500", "evidence_first", 8, "first", reminder["case_id"]) not in misses
    assert ("A", "500", "evidence_first", 8, "first", paraphrase["case_id"]) in misses
    assert all(row["recall_2"] == [4, 4] for row in report["degradation"])
    assert {row["value"] for row in report["metrics"] if row["group"] == "evidence_kind"} == {"reminder", "none"}


def test_lexical_paraphrase_has_no_overlap_and_previous_turn_can_supply_context():
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    case = next(case for case in fixtures["cases"] if case["case_id"] == "landlord_threads_no_overlap")
    target = case["world"]["agents"][0]
    query_terms = _ranking.keywords(case["request"])
    assert not query_terms & _ranking.keywords(f"{target['name']} {target['first_instruction']}")
    trial = next(trial for trial in trials_for_case(case) if trial.experiment == "C")
    names, _ = measure_selection("evidence_first", trial.world, trial.query, 4, 2048)
    assert target["name"] in names
