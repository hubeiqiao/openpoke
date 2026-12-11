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
