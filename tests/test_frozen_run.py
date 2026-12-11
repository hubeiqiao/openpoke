import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from evals.run import main
from evals.sandbox import ROOT


@pytest.fixture
def checkout(tmp_path):
    root = tmp_path / "original"
    root.mkdir()
    scripts = root / "scripts"
    scripts.mkdir()
    script = scripts / "frozen_run.sh"
    shutil.copyfile(ROOT / "scripts" / "frozen_run.sh", script)
    shutil.copyfile(ROOT / ".gitignore", root / ".gitignore")
    (root / ".env").touch()
    package = root / "evals"
    package.mkdir()
    runner = package / "run.py"
    runner.write_text(
        "import json, pathlib, subprocess, sys\n"
        "assert not pathlib.Path('.env').exists()\n"
        "assert sys.argv[1] == 'live'\n"
        "journal = pathlib.Path(sys.argv[sys.argv.index('--journal') + 1])\n"
        "meta = {'sha': subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip(),\n"
        "        'detached': not subprocess.check_output(['git','branch','--show-current'], text=True).strip(),\n"
        "        'root': str(pathlib.Path.cwd()), 'args': sys.argv[2:]}\n"
        "journal.write_text(json.dumps(meta) + '\\n')\n"
        "if '--interrupt' in sys.argv: sys.exit(17)\n"
        "journal.with_suffix('.json').write_text(json.dumps(meta))\n"
        "journal.with_suffix('.md').write_text('Frozen run\\n')\n",
        encoding="utf-8",
    )

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    git("init", "-q")
    git("add", ".")
    git("-c", "user.name=Tester", "-c", "user.email=test@example.com", "commit", "-qm", "first")
    sha = git("rev-parse", "HEAD")
    runner.write_text("raise RuntimeError('The source checkout should not be executed')\n", encoding="utf-8")
    git("add", "evals/run.py")
    git("-c", "user.name=Tester", "-c", "user.email=test@example.com", "commit", "-qm", "second")
    return root, script, sha, git


def invoke(checkout, *args):
    root, script, sha, _ = checkout
    return subprocess.run(
        ["bash", str(script), sha, *args], cwd=root, env={**os.environ, "PYTHON": sys.executable},
        capture_output=True, text=True,
    )


def test_frozen_run_uses_selected_detached_commit_and_copies_only_its_artifacts(checkout):
    root, _, sha, git = checkout
    result = invoke(checkout, "--model", "scripted", "--dry-run")
    assert result.returncode == 0, result.stderr
    outputs = root / "evals" / "runs-local"
    assert sorted(path.suffix for path in outputs.iterdir()) == [".json", ".jsonl", ".md"]
    [report] = outputs.glob("*.json")
    meta = json.loads(report.read_text(encoding="utf-8"))
    assert meta["sha"] == sha and meta["detached"]
    assert not Path(meta["root"]).is_relative_to(root)
    assert meta["args"][:3] == ["--model", "scripted", "--dry-run"]
    assert git("worktree", "list", "--porcelain").count("worktree ") == 1


def test_frozen_run_refuses_dirty_source(checkout):
    root, _, _, git = checkout
    (root / "evals" / "run.py").write_text("uncommitted edit", encoding="utf-8")
    result = invoke(checkout, "--dry-run")
    assert result.returncode != 0 and "dirty" in result.stderr.lower()
    assert not (root / "evals" / "runs-local").exists()
    assert git("worktree", "list", "--porcelain").count("worktree ") == 1


def test_frozen_runner_can_run_twice_without_dirtying_source(checkout):
    root, _, _, git = checkout
    first = invoke(checkout, "--model", "scripted", "--dry-run")
    assert first.returncode == 0, first.stderr
    second = invoke(checkout, "--model", "scripted", "--dry-run")
    assert second.returncode == 0, second.stderr
    assert len(list((root / "evals" / "runs-local").glob("*.jsonl"))) == 2
    assert git("status", "--porcelain") == ""


def test_frozen_run_preserves_journal_on_evaluator_failure(checkout):
    root, _, _, git = checkout
    result = invoke(checkout, "--interrupt")
    assert result.returncode == 17
    [journal] = (root / "evals" / "runs-local").iterdir()
    assert journal.suffix == ".jsonl"
    assert git("worktree", "list", "--porcelain").count("worktree ") == 1


def test_live_report_embeds_the_exact_fingerprints_used_by_the_journal(tmp_path, monkeypatch):
    journal = tmp_path / "audit.jsonl"
    monkeypatch.setattr(sys, "argv", [
        "evals.run", "live", "--model", "scripted", "--dry-run", "--cases", "pause_sump_pump",
        "--versions", "fix", "--sizes", "10", "--journal", str(journal),
    ])
    main()
    [report] = tmp_path.glob("*.json")
    [markdown] = tmp_path.glob("*.md")
    [record] = map(json.loads, journal.read_text(encoding="utf-8").splitlines())
    provenance = json.loads(report.read_text(encoding="utf-8"))["provenance"]
    assert provenance == {
        "commit": record["source_sha"],
        "versions": ["fix"],
        "case_sets": ["pause_sump_pump"],
        "source_fingerprint": record["source_fingerprint"],
        "case_fingerprints": {"pause_sump_pump": record["case_fingerprint"]},
    }
    rendered = markdown.read_text(encoding="utf-8")
    assert all(value in rendered for value in (
        record["source_sha"], record["source_fingerprint"], record["case_fingerprint"], "fix", "pause_sump_pump",
    ))
