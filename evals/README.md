# OpenPoke offline agent routing

Run from the worktree root with the assignment virtualenv.

```sh
export PATH=/opt/homebrew/opt/node@22/bin:$PATH
/Users/joehu/Projects/interviews/general-magic/openpoke/.venv/bin/python -m pytest tests -q
/Users/joehu/Projects/interviews/general-magic/openpoke/.venv/bin/python -m evals.run offline
```

- `tests/conftest.py` redirects persistent state to pytest temporary directories
  and stubs startup, settings and external clients.
- `tests/test_routing_runtime.py` scripts model turns through the real
  interaction, dispatch and batch paths. The other runtime tests cover the
  SQLite owner boundary and retain the upstream tool-error and batch-wait
  reproductions for their later fixes.
- `evals/fixtures/cases.json` defines 12 hand-written cases across four task
  types and describes their expected outcomes.
- `evals/selectors.py` exposes `select(world, query, recent, k, max_bytes)`.
  Full roster includes every agent. Last K created takes the newest suffix.
  Both evidence variants use the production ranker and renderer. The ablation
  omits reminder evidence while keeping the first instruction as purpose.
- `evals/offline.py` moves each designated agent through the first, middle and
  last slots at each size with a fixed, seeded distractor pool. The two-agent
  roster uses both distinct slots. It reports recall by task type, bytes, and
  per-case summaries with missed positions. Only required and preferred reuse
  cases have designated recall targets.
- `evals/run.py` writes `evals/results/offline-<git short sha>.*`. The committed
  reports use the base commit that was HEAD when generated. The upstream
  baseline is `5b5f635`. The commit-2 comparison was generated on `ead1c49`.
  The upstream Markdown is retained and its JSON groups the same observations.

Byte counts cover the contents of `<active_agents>` for every variant.
Production caps the entire XML block at 2 KB and eight agents. K=16 is an
offline comparison point. `InteractionResult` also exposes the number of
search calls, routing context bytes across the actual loop, and dispatch events
that include completions as asynchronous executions finish.

Candidate recall measures whether the target appeared in the returned list.
The results do not measure live model decisions or task completion.
