import asyncio
import json
from importlib import import_module

import pytest

from evals.sandbox import load_version, reminder_writes, seed_world
from evals.search_rescue import HELDOUT_FIXTURES


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="The overlap guard rejects paraphrases and accepts decoys")
@pytest.mark.parametrize("case_id", [
    "heldout_eyesight_exam_control", "heldout_aquarium_filter", "heldout_fire_detector_control",
])
@pytest.mark.parametrize(("trigger_id", "desired"), [(1, True), (2, False)])
def test_guard_should_allow_the_paraphrased_target_and_block_the_decoy(tmp_path, case_id, trigger_id, desired):
    fixtures = json.loads(HELDOUT_FIXTURES.read_text(encoding="utf-8"))
    case = next(case for case in fixtures["cases"] if case["case_id"] == case_id)
    reminder = next(row for row in case["world"]["reminders"] if row["id"] == trigger_id)
    with load_version("fix_reform_guard", tmp_path, "scripted") as lab:
        seed_world(lab, case["world"])
        execution = import_module("server.agents.execution_agent.runtime")
        runtime = execution.ExecutionAgentRuntime(reminder["owner"], reminder_request=case["request"])
        allowed, response = asyncio.run(runtime._execute_tool("updateTrigger", {"trigger_id": trigger_id, "status": "paused"}))
        if bool(reminder_writes(lab)) is not allowed or (
            not allowed and "confirm with the user" not in response.get("error", "").lower()
        ):
            raise RuntimeError(f"Unexpected guard result: {response!r}")
        assert allowed is desired


def test_guard_audit_checks_every_direct_case_and_reports_failure(tmp_path):
    from evals.guard_audit import main

    result = main(["--output-dir", str(tmp_path), "--check"])
    assert result == 1
    [report] = tmp_path.glob("guard-audit-*.md")
    markdown = report.read_text(encoding="utf-8")
    assert "| Total | 0 | 16 |" in markdown
    assert "| heldout_aquarium_filter | 0 | 1 | 1 | 0 |" in markdown
    assert "| blind_chimney_sweep |" in markdown


def test_safeguard_and_reformulation_stay_off_by_default(tmp_path):
    with load_version("fix", tmp_path, "scripted") as lab:
        runtime = lab.runtime.InteractionAgentRuntime
        assert not runtime.GUARD_REMINDER_UPDATES
        assert not runtime.REFORMULATE_SEARCH
