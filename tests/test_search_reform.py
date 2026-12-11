import asyncio
import json

import pytest

from evals.live import run_matrix
from evals.sandbox import load_version
from evals.search_rescue import FIXTURES


@pytest.mark.parametrize("version", ["fix", "fix_reform", "fix_guard", "fix_reform_guard"])
def test_search_reformulation_limits_distinct_queries_per_turn(tmp_path, version):
    queries = ("flow sensor", "SENSOR FLOW", "pump impeller", "other words", "pump impeller")
    turns = []
    reformulates = "reform" in version

    with load_version(version, tmp_path, "scripted") as lab:
        assert lab.runtime.InteractionAgentRuntime.GUARD_REMINDER_UPDATES == version.endswith("_guard")
        async def model(*, messages, system, tools, **kwargs):
            assert ("one more search" in system.lower()) == reformulates
            search = next(tool["function"] for tool in tools if tool["function"]["name"] == "search_agents")
            assert ("one more search" in search["description"].lower()) == reformulates
            previous = [json.loads(message["content"]) for message in messages if message["role"] == "tool"]
            index = len(previous)
            if index == len(queries):
                turns.append(previous)
                return {"choices": [{"message": {"content": "Which part did you mean?"}}]}
            return {"choices": [{"message": {"tool_calls": [{
                "id": f"search-{index}", "type": "function",
                "function": {"name": "search_agents", "arguments": json.dumps({"query": queries[index]})},
            }]}}]}

        lab.runtime.request_chat_completion = model
        runtime = lab.runtime.InteractionAgentRuntime()

        async def exercise():
            for _ in range(2):
                result = await runtime.execute("Find the equipment log.")
                assert result.success and result.response.endswith("?")

        asyncio.run(exercise())
    for turn in turns:
        assert [reply["status"] for reply in turn] == (
            ["success"] * 3 + ["error"] * 2 if reformulates else ["success"] * 5
        )
        if reformulates:
            assert all("ask" in reply["error"]["message"].lower() for reply in turn[-2:])


def test_reformulation_rescues_heldout_changes_and_controls_act_after_one_search():
    fixtures = FIXTURES.with_name("search_rescue_heldout.json")
    cases = json.loads(fixtures.read_text(encoding="utf-8"))["cases"]
    rows = asyncio.run(run_matrix(cases, ("fix_reform",), (100,), 1, "scripted"))
    for case, row in zip(cases, rows, strict=True):
        assert row["routing"] and row["outcome"] and row["search_rescue"]["sqlite_state_matches"]
        searches = [
            tool["arguments"]["query"] for call in row["calls"]
            for reply in call["model_replies"] for tool in reply["tool_calls"] if tool["name"] == "search_agents"
        ]
        if case.get("positive_control"):
            assert searches == case["reformulations"]
            assert row["follow_up"] is None and row["initial"]["submitted"] == 1
        else:
            assert searches == [case["request"], case["reformulations"][0]]
            assert row["search_rescue"]["pages"][0]["agents"]
            if case["expected"]["action"] == "clarify":
                assert row["initial"]["submitted"] == 0 and row["follow_up"]["submitted"] == 1
