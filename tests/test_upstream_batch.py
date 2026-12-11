import asyncio
from unittest.mock import AsyncMock


def test_upstream_callback_serialization_loses_result_boundaries(upstream):
    result = upstream.execution.ExecutionResult
    manager = upstream.batch.ExecutionBatchManager()
    first = result("A", True, "Prepared the draft.")
    second = result("B", True, "updated")

    # Compare only serialized text. No callback is sent into the interaction loop.
    combined = manager._format_batch_payload([first, second])
    multiline = result("A", True, first.response + "\n" + manager._format_batch_payload([second]))
    # UPSTREAM BUG: fixed in commit 2
    assert manager._format_batch_payload([multiline]) == combined


def test_upstream_unrelated_fast_results_wait_for_slow_execution(upstream, monkeypatch):
    result = upstream.execution.ExecutionResult
    manager = upstream.batch.ExecutionBatchManager(timeout_seconds=2)
    dispatch = AsyncMock()
    monkeypatch.setattr(manager, "_dispatch_to_interaction_agent", dispatch)

    async def run():
        slow_started = asyncio.Event()
        release_slow = asyncio.Event()

        class FakeRuntime:
            def __init__(self, agent_name):
                self.name = agent_name

            async def execute(self, instructions):
                if self.name == "Monthly email summary":
                    slow_started.set()
                    await release_slow.wait()
                    await asyncio.sleep(0.02)
                else:
                    await asyncio.sleep(0.001)
                return result(self.name, True, instructions)

        monkeypatch.setattr(upstream.batch, "ExecutionAgentRuntime", FakeRuntime)
        async with asyncio.TaskGroup() as tasks:
            slow = tasks.create_task(
                manager.execute_agent("Monthly email summary", "Summary ready", "request-1")
            )
            await asyncio.wait_for(slow_started.wait(), timeout=1)
            fast = await asyncio.gather(
                manager.execute_agent("Alice's reply", "Alice replied", "request-2"),
                manager.execute_agent("Q3 budget", "Draft ready", "request-3"),
                manager.execute_agent("Ottawa lease", "Lease found", "request-4"),
            )
            try:
                assert all(entry.success for entry in fast)
                assert not slow.done()
                # UPSTREAM BUG: fixed in commit 2
                dispatch.assert_not_awaited()
            finally:
                release_slow.set()

        assert slow.result().success
        # UPSTREAM BUG: fixed in commit 2
        dispatch.assert_awaited_once()
        [payload] = dispatch.await_args.args
        # UPSTREAM BUG: fixed in commit 2
        assert set(payload.splitlines()) == {
            f"[SUCCESS] {entry.agent_name}: {entry.response}" for entry in [*fast, slow.result()]
        }

    asyncio.run(run())
