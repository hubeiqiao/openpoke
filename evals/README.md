# OpenPoke offline roster baseline

Run from the worktree root with the assignment virtualenv.

```sh
export PATH=/opt/homebrew/opt/node@22/bin:$PATH
/Users/joehu/Projects/interviews/general-magic/openpoke/.venv/bin/python -m pytest tests -q
/Users/joehu/Projects/interviews/general-magic/openpoke/.venv/bin/python -m evals.run offline
```

Use `pytest tests/test_upstream_roster.py -q -s` with the same interpreter and PATH
to see the sizes measured through the real prompt builder.

- `tests/conftest.py` isolates storage in pytest's temporary directories and
  stubs application startup, environment settings and external clients.
- `tests/test_upstream_*.py` exercises the upstream prompt, runtime, batch
  and persistence paths. Inline `UPSTREAM BUG` comments identify assertions
  that capture faulty baseline behavior. The owner-binding check inspects the
  runtime signature. The SQLite check exercises normal owner scoping.
- `tests/test_offline_eval.py` checks that each case appears in the full sweep
  and only cases with a designated agent contribute to recall.
- `evals/fixtures/cases.json` defines 12 hand-written cases across four task
  types, with agent history, reminder ownership and expected outcomes.
- `evals/selectors.py` exposes `select(world, query, recent, k, max_bytes)` via
  two implementations. A world includes agents in creation order and reminders.
  `recent` is a list of recent agent names, empty in the baseline sweep.
  The full roster ignores K and the byte budget. The newest-agents selector
  takes the most recent suffix that fits both.
- `evals/offline.py` pads the roster from a fixed, seeded name pool, keeping
  fixture reminders and instructions fixed. Each case runs at every size and
  moves the same target through the first, middle and last creation positions.
  The two-agent roster uses its two distinct positions. Cases without a
  designated agent rotate a fixture agent and report recall as null.
- `evals/run.py` writes Markdown and per-trial JSON to
  `evals/results/offline-<git short sha>.*`. The committed reports use the
  upstream source SHA, `5b5f635`, which was HEAD when they were generated.

Byte counts cover the UTF-8 contents of `<active_agents>`, including both
framing newlines. Candidate recall means the target appeared in the returned
list at the configured K. The full baseline includes every agent at every K.
The table aggregates the required and preferred reuse trials. Expected trigger
changes and clarification behavior are fixture data for later outcome checks.

This commit has no live model layer. It measures roster size and candidate
inclusion. Model decisions and task completion remain unmeasured.
