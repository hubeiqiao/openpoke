import asyncio
import json
import sys

from evals.live import run_matrix
from evals.offline import FIXTURES
from evals.run import main


def test_regrade_writes_new_reports_and_marks_the_exact_missing_trace(tmp_path, monkeypatch):
    cases = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    case = next(case for case in cases if case["case_id"] == "new_piano_tuning")
    trials = asyncio.run(run_matrix([case], ("fix",), (10,), 3, "scripted-model"))
    assert all(trial["outcome"] for trial in trials)
    trials[1]["final_user_visible_messages"] = ["The draft is ready."]
    del trials[2]["final_user_visible_messages"]
    source = tmp_path / "live-saved.json"
    original = json.dumps({"trials": trials})
    source.write_text(original, encoding="utf-8")

    monkeypatch.setattr(sys, "argv", ["evals.run", "regrade", str(source)])
    main()

    assert source.read_text(encoding="utf-8") == original
    report = json.loads(source.with_name("live-saved-regraded.json").read_text(encoding="utf-8"))
    assert [trial["regraded_outcome"] for trial in report["trials"]] == [True, False, None]
    assert report["trials"][2]["unavailable_reason"] == "missing final_user_visible_messages"
    assert report["summary"] == [{
        "version": "fix", "task_type": "new_task", "trials": 3, "saved_pass": 3,
        "regraded_pass": 1, "unavailable": 1,
    }]
    markdown = source.with_name("live-saved-regraded.md").read_text(encoding="utf-8")
    assert "new_piano_tuning" in markdown and "missing final_user_visible_messages" in markdown
