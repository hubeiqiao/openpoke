import asyncio
import json

import pytest

from evals import live, trials
from evals.offline import FIXTURES, result_json
from evals.search_rescue import FIXTURES as RESCUE_FIXTURES
from evals.trials import run_matrix


def fixture_cases():
    original = json.loads(FIXTURES.read_text(encoding="utf-8"))["cases"]
    rescues = json.loads(RESCUE_FIXTURES.read_text(encoding="utf-8"))["cases"]
    return [original[0], rescues[0], rescues[4]]


def test_parallel_and_sequential_reports_match_with_isolated_trial_state(tmp_path):
    cases = fixture_cases()
    versions = ("upstream", "last8", "fix")
    args = (cases, versions, (10, 100), 1, "scripted-model")
    progress = []
    checkpoint = tmp_path / "parallel.jsonl"
    sequential = asyncio.run(run_matrix(*args))
    parallel = asyncio.run(run_matrix(
        *args, jobs=4, journal=checkpoint, source_sha="current-source", progress=progress.append,
    ))
    assert len(parallel) == len(progress) == len(checkpoint.read_text().splitlines()) == 18
    assert len(set(progress)) == 18
    assert all("] finished · " in line for line in progress)
    assert all(row["outcome"] for row in parallel if row["version"] == "fix")
    reports = [
        live.summarize(rows, versions, "scripted-model", live.estimate(rows, None), dry_run=True)
        for rows in (sequential, parallel)
    ]
    assert result_json(reports[0]) == result_json(reports[1])
    assert live.live_markdown(reports[0]) == live.live_markdown(reports[1])


def test_resume_persists_before_progress_and_repairs_interrupted_tail(tmp_path, monkeypatch):
    cases = fixture_cases()
    original_run_case = live.run_case
    executed = []
    progress = []
    journal = tmp_path / "run.jsonl"

    async def observe(lab, case, size, run, **kwargs):
        executed.append((lab.version, case["case_id"], size, run))
        return await original_run_case(lab, case, size, run, **kwargs)

    def notice(line):
        if "] finished · " in line:
            key = tuple(line.split(" · ")[1:3])
            records = [json.loads(line)["trial"] for line in journal.read_text().splitlines()]
            assert key in {(trial["version"], trial["case_id"]) for trial in records}
        progress.append(line)

    monkeypatch.setattr(live, "run_case", observe)
    versions, sizes = ("fix",), (10,)
    config = {"journal": journal, "source_sha": "same-source", "progress": notice}
    first = asyncio.run(run_matrix(cases[1:2], versions, sizes, 1, "same-model", **config))
    valid_prefix = journal.read_bytes()
    with journal.open("ab") as stream:
        stream.write(b'{"source_sha":"same-source","trial":')

    resumed = asyncio.run(run_matrix(cases, versions, sizes, 1, "same-model", **config))
    assert len(executed) == 3
    assert sum("] resumed · " in line for line in progress) == 1
    assert result_json({"trials": [resumed[1]]}) == result_json({"trials": first})
    assert journal.read_bytes().startswith(valid_prefix)
    assert len(journal.read_text().splitlines()) == 3

    asyncio.run(run_matrix(cases[1:2], versions, sizes, 1, "other-model", **config))
    asyncio.run(run_matrix(cases[1:2], versions, sizes, 1, "same-model", **{**config, "source_sha": "other-sha"}))
    assert len(executed) == 5
    assert len(journal.read_text().splitlines()) == 5


@pytest.mark.parametrize("edit", [
    "case", "server/agents/interaction_agent/system_prompt.md",
    "server/agents/interaction_agent/runtime.py",
])
def test_resume_requires_matching_case_and_source_contents(tmp_path, monkeypatch, edit):
    case = fixture_cases()[0]
    checkout = tmp_path / "checkout"
    monkeypatch.setattr(trials, "ROOT", checkout, raising=False)
    source = checkout / edit
    if edit != "case":
        source.parent.mkdir(parents=True)
        source.write_text("original contents", encoding="utf-8")
    progress = []

    def evaluate():
        return asyncio.run(run_matrix(
            [case], ("fix",), (10,), 1, "test-model", journal=tmp_path / "run.jsonl",
            source_sha="same-commit", progress=progress.append,
        ))

    evaluate()
    evaluate()
    if edit == "case":
        case["request"] += " Please do that today."
    else:
        source.write_text("uncommitted edit", encoding="utf-8")
    evaluate()
    evaluate()

    assert [line.split(" · ")[0].split()[-1] for line in progress] == [
        "finished", "resumed", "finished", "resumed",
    ]
