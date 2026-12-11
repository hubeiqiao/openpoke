"""Check archived scripted executor output using today's delivery grader."""

from .metrics import delivery_evidence
from .metrics_audit import historical_cases


def reference_coverage(commit):
    cases = [
        case for case in historical_cases({"source_sha": commit}).values()
        if case["task_type"] == "new_task"
    ]
    if not cases:
        raise ValueError(f"No new-task fixtures at {commit}")
    passes = []
    for case in cases:
        expected = case["expected"]
        message = "Done. Result for the user: " + expected["deliverable"]
        if delivery_evidence(case, expected, [message])["success"]:
            passes.append(case["case_id"])
    return {"passed": len(passes), "total": len(cases), "cases": passes}


if __name__ == "__main__":
    for revision in ("2909092", "6b1670c"):
        counts = reference_coverage(revision)
        print(f"{revision} scripted executor delivery coverage · {counts['passed']}/{counts['total']}")
