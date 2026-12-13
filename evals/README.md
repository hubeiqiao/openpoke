# OpenPoke offline agent routing

Run from the worktree root with the assignment virtualenv.

```sh
python -m pytest tests -q
python -m evals.run offline
```

To build the local results
page from the saved evidence, run `python scripts/build_report.py` and open
`site-local/index.html`. The generated HTML, JSON and `dispatch.md` stay outside version control.

- `tests/conftest.py` redirects persistent state to pytest temporary directories
  and stubs startup, settings and external clients.
- `tests/test_routing_runtime.py` scripts model turns through the real
  interaction, dispatch and batch paths. The other runtime tests cover the
  SQLite owner boundary, verify the fixed tool-error reporting, and retain
  the upstream batch-wait reproduction.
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
  baseline is `5b5f635`. The reproduction baseline (commit 1) was generated on `ead1c49`.
  The upstream Markdown is retained and its JSON groups the same observations.

Byte counts cover the contents of `<active_agents>` for every variant.
Production caps the entire XML block at 2 KB and eight agents. K=16 is an
offline comparison point. `InteractionResult` also exposes the number of
search calls, routing context bytes across the actual loop, and dispatch events
that include completions as asynchronous executions finish.

Candidate recall measures whether the target appeared in the returned list.
The results do not measure live model decisions or task completion.

## What a live trial measures

The interaction model runs live through the real interaction loop, including
tool selection, routing, clarifying questions and replies after callbacks.
The [scripted executor](scenario.py) searches a synthetic mailbox and applies
reminder changes through the owner-scoped service in a temporary SQLite
database. The [grader](metrics.py) checks the recorded writes, visible replies
and other trial evidence. The runs do not exercise a live execution model,
real mail or an external task service.

For new tasks, any nonempty `complete_task.task` string earns the fixture's
deliverable, even an instruction about a piano tuner in a stroller-donation
case. Success measures whether the interaction model routed the work and
relayed the expected content under this protocol. It cannot establish that
the delegated instruction was accurate or that a helper could do the work.
The [offline controls](../tests/test_live_eval.py) opt into
`ScriptedExecutor(..., strict_tasks=True)` to require every non-stopword
request term in the instruction. This lexical check can reject paraphrases
and accept misleading instructions. Frozen runs and their grades are unchanged.

## Controlled experiments and routing harness

Fixture v2 preserves the 12 v1 scenarios and adds 32 hand-written cases.
`evidence_kind` describes what distinguishes the intended agent in the fixture.
`none` includes new work and preferred-reuse cases whose current request offers
no lexical evidence. Preferred cases include a synthetic mailbox with a target
thread and expected answer. Ambiguous cases include one scripted clarification.

```sh
openpoke_python=python
"$openpoke_python" -m evals.run offline --experiments
"$openpoke_python" -m evals.run live --model anthropic/claude-haiku-5.5 \
  --cases pilot --versions upstream,last8,fix --sizes 10,500 --runs 1 --dry-run \
  --input-price-per-million 0.1 --output-price-per-million 0.5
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
are USD per million tokens. The commands above use OpenRouter's listed price for
`anthropic/claude-haiku-5.5` on 2026-12-11: $0.10 input and $0.50 output.

## Saved Haiku runs and calibrated estimates

Start with the [main 1,584-trial comparison](results/live-provider-5c3b83f.md),
the frozen [Stage 1 search decision](results/reformulation-decision-ccd1b8e.md),
and the frozen [Stage 2 fix-only regression screen](results/stage2-fix-ccd1b8e.md).
In the main run, early reminder changes on ambiguous requests fell from 52/132
to 5/132, and correct routes increased from 220/528 to 498/528. That comparison
predates the search pagination, multiple-reminder excerpts and corrected-retry
fixes. The later `2909092` fix-only rerun reported 471/528 on the legacy
scripted outcome check. That grade could credit a stub's success without
showing that the user received the result. [Interim report](results/live-provider-2909092-fix44.md)

The `a66caa488aa5-UNFROZEN.jsonl` journal records 269 trials (upstream 96, fix 96,
fix_reform 77, and no safeguard trials). The runner used a mutable working
directory, so we cannot guarantee a single source snapshot. We excluded the
stopped run from reported results and reran it from a frozen checkout. Cost is
computed from tokens ($2.64); the provider reported $0.

Total recorded spend is **$23.19 computed from tokens**, at $0.10/M input and
$0.50/M output. Earlier spend was $21.51, from eight completed provider
reports ($18.87 before adding the unfrozen run) and the unfrozen journal
($2.64). The two frozen reports add $1.03 and $0.65. Totals use unrounded
costs. Dry runs and regrades add no spend. The provider-reported total is $0.

The first provider artifacts, `live-provider-1be55a8.json` and `.md`, are
retained as recorded from fixture v2. Their turn grades and dispatch events
can be audited, but they cannot recover model wording, tool arguments, mailbox
retrievals, or SQLite before/after rows. Fixture v3 spells out the two
draft-only tasks and adds independent mailbox search terms and answer checks.

New trial reports record each model reply up to 500 characters, tool calls
with arguments, every user-visible reply, executor observations, and SQLite
snapshots. Routing scores the first accepted dispatch, and each turn reports
extra dispatches separately. A preferred outcome requires an observed retrieval
of the correct thread and an answer supported by the fixture. A new-task
outcome requires a successful execution from a newly created agent and a
user-visible deliverable that satisfies the fixture's fact groups.

`python -m evals.run regrade path/to/live-report.json` applies the current
outcome grader to the saved messages, dispatches, execution observations and
SQLite snapshots. It writes `-regraded.json` and `-regraded.md` beside the
original. The reports identify any trial that lacks required evidence.

`python -m evals.run audit-metrics path/to/live-report.json --output-dir audit-output`
adds stage metrics to a separate report. Pass `--sample audit-output/delivery-sample.md`
to inspect up to two delivery passes and two failures per new-task case.
Each sample includes the visible replies and the checks they matched.

Live trial rows retain `outcome` as the legacy grade. The independent metrics
distinguish retrieval, routing, execution, user-visible delivery, appropriate
and unnecessary clarification, unintended reminder writes, and combined
success. The c13 grader requires a delivered draft body, and a reminder
confirmation must identify the changed target and agree with SQLite. Combined
success requires runtime completion, applicable task checks, the expected
final reminder state and zero unintended writes. The sandbox logs committed
SQLite mutations, including repeat or reversed transitions on the target.
A new-agent task has no retrieval target. Old artifacts without shown rosters,
search pages or write logs carry unavailable metrics. [Grading audit](results/grading-fixes-c13.md)

`python -m evals.executor_comparability` feeds archived scripted executor
outputs into the current delivery grader. It passes 2/11 at `2909092` and
11/11 at `6b1670c`. The executor change makes delivery scores from the older
runs incomparable with newer runs. Compare delivery only between versions
within the same run.
Each regraded trial labels metrics as observed, reconstructed, or unavailable.
Combined success is unavailable when any required metric is unavailable.
Delivery producer is based on callback content available when the user reply
was recorded. Archived producer attribution uses the original fixed executor
text when recognizable and otherwise reports unknown if the source is unclear.

```sh
openpoke_python=python
pilot=evals/results/live-provider-1be55a8.json
reference=evals/results/live-dry-23a2f51.json
"$openpoke_python" -m evals.run audit-pilot "$pilot" \
  --input-price-per-million 0.10 --output-price-per-million 0.50
"$openpoke_python" -m evals.run live --model anthropic/claude-haiku-5.5 \
  --cases pilot --sizes 10,500 --runs 1 --dry-run \
  --calibrate-from "$pilot" --calibration-reference "$reference" \
  --input-price-per-million 0.10 --output-price-per-million 0.50
```

For the full projection, specify `--cases all --sizes 2,10,100,500 --runs 3`
and add `--estimate-only`. Calibration pairs the recorded provider pilot with
its original scripted run by case, version, roster size, and position. It
corrects call counts, prompt growth across turns, and prompt token density,
and uses the observed output tokens per call. For unmeasured sizes it
interpolates over log roster size and clamps outside 10–500. This is a budget
projection based on first-pilot behavior. Provider-reported cost and cost
computed from returned tokens at the CLI prices are separate fields.

## Search-rescue cohort

`--cases all` still selects the 44 original cases. Add `search_rescue` to select
the eight rescue cases as well, or pass `--cases search_rescue` on its own.
The v2 layouts need at least ten agents. They use distinct reminder payloads
and give hidden targets no content words in common with the initial request.
Recent unrelated work and a few hand-written look-alikes fill the first roster.
The evaluator checks the names in the actual first prompt before sending it to
any transport. The create case has no existing target. The clarification case
has one hidden owner whose two distinct reminders must both appear in a
search result.

Each fixture lists one to three plausible search reformulations. In the seeded
fix directory, at least one must return the target and expected evidence on its
first page. These queries drive the scripted search and validate fixture
solvability. Provider prompts receive only the user's request and the normal
interaction context. The original fixture is archived as
`fixtures/search_rescue_v1.json` alongside the saved v1 run
`results/live-provider-2909092-rescue-v1.json`. Its duplicated distractor
reminders made clarification reasonable and invalidate that run as a measure of
search rescue.

The fix and last8 retain their normal roster rendering. A full upstream
roster would always contain the target, so the upstream rescue control
withholds that row from the prompt while preserving the persisted directory.
Both legacy controls lack the search tool. Interpret their scores as
held-out controls. The original 44-case comparison uses unmodified upstream
roster rendering.

Rescue scores have their own table covering search calls, target inclusion
in delivered search results, the expected reuse or clarify/create action,
unnecessary creations, and SQLite state. The scripted model dispatches to a
hidden target only after it appears in an actual tool reply. The dry run tests
the harness and search plumbing.

`--cases search_rescue_heldout` selects eight additional cases. The literal
request returns a plausible decoy in each case. The fix prompt hides the target
at 100 and 500 agents, and a natural rewording returns it on the first page.
The cases include two controls that act after one precise search and an
ambiguous case that asks which reminder to change.

`--versions upstream,fix,fix_reform` compares the existing fix with an opt-in
prompt and tool rule that asks for one distinct reformulation after a weak
match. After two distinct queries in a turn, the tool directs the model to
dispatch to a clear match or ask. The reformulation dry run deliberately
scripts the literal query first, except in the controls. Calibration uses
the measured fix rates for variants without their own paired pilot data.

`fix_guard` applies the safeguard alone. `fix_reform_guard` combines it with
reformulation. Both check the source user text at the reminder write
boundary. A guarded write needs distinctive words that identify the existing
payload and no equally strong match from the same owner's active or paused
reminders. Paraphrases can require confirmation even after retrieval finds the
right owner. A callback without a linked user turn also requires confirmation.
The ordinary fix and reformulation variants provide comparisons with the guard disabled.

The overlap guard allowed 0/16 correct writes and 9/21 wrong writes. It stays
off in production. The strict xfails record the known behavior. Keyword overlap
can retrieve candidates but cannot authorize a write. Run
`python -m evals.guard_audit --check` to probe the real write tool offline. The
check exits nonzero on a blocked correct target or an accepted wrong reminder.
[Guard audit](results/guard-audit-1e31be7.md)

The pre-registered rule keeps `REFORMULATE_SEARCH` off. Correct updates rose
by 8/48 held-out and 6/36 blind, and unintended writes did not rise. Held-out
unnecessary clarification rose by six against a limit of two. The blind cohort
has six scenarios. The retained fix still made off-target writes for the
aquarium and perennials lookalikes. Confirmation bound to one reminder is an
open problem. [Decision record and cohort table](results/reformulation-decision-ccd1b8e.md)

Stage 2 screened the retained fix in 176 trials. It recorded 172 correct routes,
175 successful executions, 164 deliveries, 44 appropriate clarifications, one
unnecessary clarification, zero unintended writes and 160 combined successes.
[Stage 2 summary](results/stage2-fix-ccd1b8e.md)

## Trial checkpoints and workers

Live and dry runs append each finished trial to a JSONL journal and print a
progress line. The default journal and final JSON and Markdown reports use
`evals/results/live-<mode>-<sha>-<case-set>-<configuration>` as their stem.
The configuration digest covers the case and source contents, model, versions,
sizes and repeat count. Pass `--journal /path/to/run.jsonl` to choose a
checkpoint and write reports beside it with an additional `-run` suffix.
Resume requires the same SHA, model, mode, case, version, roster size, run
number, and content fingerprints. Uncommitted source or fixture edits
invalidate affected rows. Journals written before fingerprinting remain
readable. A partial final line from an interruption is discarded on resume.

The interaction runtime now reserves two calls during search paging, for a
dispatch and a reply (`996917e`). Each new callback still starts an independent
eight-call budget. [Interaction runtime](../server/agents/interaction_agent/runtime.py)

`--jobs 4` runs up to four trials in isolated worker processes. Each parallel
trial has its own imports, roster, SQLite database and event loop. Final
reports follow matrix order regardless of worker completion order.

`--max-cost USD` checks computed journal spend and reserves twice the
largest estimated trial for each in-flight and proposed trial of its
version. If admitting a trial would exceed the cap, the runner stops
submitting work, drains outstanding trials, saves the journal and partial
report, and exits nonzero. The cap uses token-based cost even when the
provider reports zero. In-flight usage can exceed its estimate. Reports
record the calibration inputs, per-version estimates and charged total.
To resume, reuse the journal at the same commit. For a separate stage,
pass the remaining budget as its cap.

For a paid run, export `OPENROUTER_API_KEY` in the calling shell and invoke
`scripts/frozen_run.sh COMMIT` followed by the live evaluator arguments. Set
`PYTHON` to the path of the Python interpreter with OpenPoke's dependencies
when needed. The wrapper checks for a clean source checkout, gives the run a
unique journal, and copies its reports and journal back from the detached
checkout into the git-ignored `evals/runs-local/` directory. A failed run
also preserves any journal it wrote. Each Markdown
report records the full commit, versions, case sets, and the same source and
case fingerprints used by the journal.

```sh
python -m evals.run live --model anthropic/claude-haiku-5.5 \
  --cases all search_rescue --versions upstream,last8,fix \
  --sizes 10,500 --runs 1 --jobs 4 --dry-run
```

## Post-hoc Stage 1 audit

Run `python -m evals.audit_stage1` offline to print the [sensitivity report](results/stage1-grader-sensitivity-ccd1b8e.md). It verifies the frozen journal checksum, replays the original clarification labels using saved delivery evidence and applies the same added phrases to both arms. It also counts first-turn questions with no dispatch, with and without required clarifications.

Broader phrasing reverses the held-out comparison from 10 vs 16 to 18 vs 16. The effect on user burden remains uncertain. The [pre-registered decision](results/reformulation-decision-ccd1b8e.md) and original grades stand. Reformulation stays off until a new controlled run supports enabling it.

The separate combined recount includes verified wrong writes in `blind_kids_haircuts` as failures despite missing follow-ups. The totals change from 41/126 and 57/126 to 41/132 and 57/132 for fix and fix_reform respectively.
