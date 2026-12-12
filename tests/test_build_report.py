import json
import subprocess
import sys
from pathlib import Path


def test_build_report_uses_saved_figures_and_local_links(tmp_path):
    root = Path(__file__).resolve().parents[1]
    output = tmp_path / "report"
    subprocess.run(
        [sys.executable, str(root / "scripts" / "build_report.py"), "--output-dir", str(output)],
        cwd=tmp_path, check=True,
    )
    result = json.loads((output / "results.json").read_text(encoding="utf-8"))
    page = (output / "index.html").read_text(encoding="utf-8")
    assert "OpenPoke: Fixing Execution Agent Overload" in page
    assert result["main"]["trials"] == 1584
    assert result["main"]["versions"]["upstream"]["early_changes"] == 52
    assert result["main"]["versions"]["fix"]["routing"] == 498
    assert result["rescue"]["cohorts"]["heldout"]["fix_reform"]["correct_update"] == 26
    assert result["rescue"]["cohorts"]["blind"]["scenarios"] == 6
    assert result["guard"]["wrong_allowed"] == 9
    assert result["stage2"]["combined_success"] == 160
    assert round(result["cost"]["total_usd"], 2) == 23.19
    assert "<svg " in page and "prefers-color-scheme" in page and 'scope="col"' in page
    assert "http://" not in page and "https://" not in page
    assert all(not Path(link).is_absolute() and (output / link).is_file() for link in result["links"].values())
    expected = {
        "upstream": (46, [51, 84, 82, 3]),
        "last8": (85, [37, 75, 114, 0]),
        "fix": (0, [132, 132, 107, 127]),
    }
    tasks = ["required_reuse", "preferred_reuse", "new_task", "ambiguous"]
    for version, (created, routing) in expected.items():
        row = result["main"]["versions"][version]
        assert row["required_reuse_creations"] == created
        assert row["routing_by_task"] == {
            task: {"correct": count, "trials": 132} for task, count in zip(tasks, routing, strict=True)
        }
    assert result["stage2"]["overhead"] == {
        "extra_trials": 59, "extra_dispatches": 89,
        "combined_with_extra": 49, "combined_with_failure": 48, "combined_with_either": 49,
        "max_calls": {
            "case_id": "alice_childcare_invoice", "size": 500, "run": 2, "calls": 25,
            "dispatches": 9, "messages": 9, "combined_success": False,
        },
        "max_calls_success": {
            "case_id": "alice_childcare_invoice", "size": 500, "run": 1, "calls": 20,
            "dispatches": 8, "messages": 9, "combined_success": True,
        },
    }
    assert "46/132" in page and "alice_childcare_invoice" in page
    saved = root / "evals/results/dispatch-overhead-ccd1b8e.md"
    assert (output / "dispatch.md").read_text() == saved.read_text()
