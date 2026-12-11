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
- `evals/fixtures/cases.json` defines 44 hand-written cases across four task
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

## Controlled experiments and routing harness

Fixture v2 preserves the 12 v1 scenarios and adds 32 hand-written cases.
`evidence_kind` describes what distinguishes the intended agent in the fixture.
`none` includes new work and preferred-reuse cases whose current request offers
no lexical evidence. Preferred cases include a synthetic mailbox with a target
thread and expected answer. Ambiguous cases include one scripted clarification.

```sh
export PATH=/opt/homebrew/opt/node@22/bin:$PATH
openpoke_python=/Users/joehu/Projects/interviews/general-magic/openpoke/.venv/bin/python
"$openpoke_python" -m evals.run offline --experiments
"$openpoke_python" -m evals.run live --model anthropic/claude-haiku-5.5 \
  --cases pilot --versions upstream,last8,fix --sizes 10,500 --runs 1 --dry-run \
  --input-price-per-million 1 --output-price-per-million 5
```

The offline experiment report shows recall at K=4, 8 and 16 by experiment level,
task type and evidence kind. Every missed trial is listed with its case,
selector, K and position. Degradation uses paired first/last target placements
at 2 and 500 agents in experiment A. Experiment C varies earlier history while
holding the single previous message used for routing fixed. Its result covers
that query surface.

The harness archives the Python and prompt sources from `5b5f635` into a
temporary directory for the upstream and last8 runs. Last8 changes only the
roster shown by upstream. Fix uses the current checkout. App startup, settings,
execution clients, Gmail and summarization are isolated. Each trial resets the
roster and seeds real temporary SQLite. The grader checks accepted dispatches,
reminder outcomes, and synthetic mailbox thread plus answer independently.
An ambiguous scenario gets one scripted follow-up when the model asks a
question. A scripted dry run supplies known answers to exercise the plumbing.
The dry-run scores do not measure model quality.

The real interaction callback loop reads simulated execution results. The
provider-run path uses the same prompts and executor and wraps the source
OpenRouter client to capture usage and cost when returned. It prints the
preflight cost before using credentials from the process environment.
Dry runs and estimates use no credentials and disable external connections.

Add `--estimate-only` to print a budget without writing a run report. The pilot
uses 10 cases, three versions, sizes 10 and 500, and one run. For the full
estimate, use `--cases all --sizes 2,10,100,500 --runs 3`. Estimates count
serialized UTF-8 bytes across every scripted model call, including repeated
history and tool schemas, at four bytes per token. Prices passed to the CLI
are unverified USD per million tokens. The commands above use $1 input and $5
output for `anthropic/claude-haiku-5.5`. Use $3 input and $15 output for
`anthropic/claude-sonnet-5.5` to reproduce the second estimate.
