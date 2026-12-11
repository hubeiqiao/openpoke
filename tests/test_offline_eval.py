import json
from collections import Counter
from itertools import product

from evals.offline import FIXTURES, K_VALUES, ROSTER_SIZES, evaluate, positions_for_size
from evals.selectors import SELECTORS


def test_offline_sweep_covers_every_case_and_counts_only_designated_targets():
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    cases = {case["case_id"]: case for case in fixtures["cases"]}
    report = evaluate("test-source")
    assert report["fixture_version"] == fixtures["version"] == 1
    assert Counter(case["task_type"] for case in fixtures["cases"]) == {
        "required_reuse": 3, "preferred_reuse": 3, "new_task": 3, "ambiguous": 3,
    }

    expected_trials = {
        (case_id, size, position, selector, k)
        for size in ROSTER_SIZES
        for case_id, position, selector, k in product(
            cases, positions_for_size(size), SELECTORS, K_VALUES
        )
    }
    rows = report["rows"]
    assert len(rows) == len(expected_trials)
    assert {
        (row["case_id"], row["roster_size"], row["position"], row["selector"], row["k"])
        for row in rows
    } == expected_trials

    for row in rows:
        if cases[row["case_id"]]["task_type"] in {"new_task", "ambiguous"}:
            assert row["candidate_recall"] is None
        elif row["selector"] == "upstream_full" or row["position"] == "last":
            assert row["candidate_recall"] is True
        elif row["position"] == "first" and row["roster_size"] > row["k"]:
            assert row["candidate_recall"] is False
