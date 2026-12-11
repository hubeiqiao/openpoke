def test_historical_executor_references_have_different_delivery_coverage():
    from evals.executor_comparability import reference_coverage

    old = reference_coverage("2909092")
    new = reference_coverage("6b1670c")
    assert old["total"] == new["total"] == 11
    assert old["passed"] == 2
    assert new["passed"] == 11
