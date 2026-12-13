# Execution agent overload in OpenPoke

OpenPoke put every helper name in every interaction-agent prompt. Sending work to an unknown name automatically created another helper, making the next prompt longer. The fix ranks helpers by reminder evidence, shows up to eight and makes creation explicit.

**4-minute walkthrough:** [video](https://youtu.be/BPWabC7cXiU) (AI-narrated) · [slides](https://hubeiqiao.com/general-magic/openpoke) · [transcript with sources](WALKTHROUGH.md)

| [Main run](evals/results/dispatch-overhead-ccd1b8e.md) | Original | Newest 8 | Fix |
|---|---:|---:|---:|
| Created a new helper when reuse was required | 46/132 | 85/132 | **0/132** |
| Correct routing across all tasks | 220/528 (41.7%) | 226/528 (42.8%) | **498/528 (94.3%)** |

**Live routing model, scripted executors.** These trials measure routing on synthetic requests. Independent execution quality remains untested. [Inspect the fix](#what-changed) · [Verify offline](#offline-verification-from-a-clean-checkout) · [Review failures](#known-limitations-and-next-steps)

## A 30-minute review

| Minutes | Where to look |
|---|---|
| 0 to 3 | Check the [three-way comparison](#main-three-way-comparison-at-5c3b83f) and its denominators. |
| 3 to 7 | Inspect the original with `git show 5b5f635:server/agents/interaction_agent/agent.py` and `git show 5b5f635:server/agents/interaction_agent/tools.py`. Follow `_render_active_agents` through the full name list and `send_message_to_agent` through unknown-name creation. |
| 7 to 12 | Follow [directory selection and paging](server/agents/interaction_agent/agent_directory.py) into [ranking and rendering](server/agents/agent_ranking.py). Check how reminder evidence competes for space. |
| 12 to 16 | Compare reuse, search and creation in [interaction tools](server/agents/interaction_agent/tools.py). Trace the owner from `build_registry` to `update_trigger` in [execution tools](server/agents/execution_agent/tools/triggers.py). |
| 16 to 21 | Check [roster bounds and migration](tests/test_upstream_roster.py), [unknown reuse and exhausted search](tests/test_routing_runtime.py), and [owner and ID checks](tests/test_upstream_runtime.py). |
| 21 to 25 | Compare [scripted execution](evals/scenario.py) with [delivery and combined grading](evals/metrics.py). Read the [receipt controls](tests/test_c13_grading.py). |
| 25 to 30 | Read the [search decision](evals/results/reformulation-decision-ccd1b8e.md) and [retained-fix screen](evals/results/stage2-fix-ccd1b8e.md), then check the limitations below. |

### Offline verification from a clean checkout

Use a full Git clone on macOS or Linux. Tests load historical code from Git. Activate a Python 3.12 environment with pytest and the [server dependencies](server/requirements.txt) installed. From the repository root, run these commands without API keys or app setup.

```sh
git cat-file -e '5b5f635^{commit}'
python -m pytest -q
python -m evals.audit_stage1
python -m evals.regrade_stage2
python scripts/build_report.py
```

Both audits print to standard output. Open `site-local/index.html` for the saved results.

## What changed

The interaction agent sees up to eight helpers in a 2 KB block, on user turns and callbacks. A matching reminder ranks first, followed by words in the agent’s name and purpose, then recent use. The prompt includes short reminder excerpts and a count so it can show competing reminders under one owner. Search pages through the rest of the directory.

Reuse, search and creation have separate tools. An unknown name on a reuse call returns suggestions. Reminder writes take their owner from the execution context, and the runtime rejects extra arguments. Dispatch events distinguish attempted, accepted and completed work. [Ranking](server/agents/agent_ranking.py) · [Interaction tools](server/agents/interaction_agent/tools.py) · [Execution runtime](server/agents/execution_agent/runtime.py)

Search now reserves capacity for dispatch and a reply, and hitting the call limit after submission preserves the accepted result (`996917e`). Tool failures reach the callback as failures, and a corrected retry clears the matching unresolved error. Roster writes use a lock file and atomic replacement. [Interaction runtime](server/agents/interaction_agent/runtime.py) · [Roster store](server/services/execution/roster.py)

## Main three-way comparison at `5c3b83f`

Haiku 5.5 ran 44 cases across three versions, four roster sizes and three repeats (1,584 trials). In the 11 ambiguous cases, initial SQLite snapshots show how often a reminder changed too soon. With two dentist reminders, the original paused one without asking in all 12 trials. The fix asked in all 12. [Three-way report](evals/results/live-provider-5c3b83f.md)

| Metric | Original | Newest 8 | Fix |
|---|---:|---:|---:|
| Ambiguous request, a reminder changed before clarification | 52/132 | 48/132 | **5/132** |
| Ambiguous request, two or more reminders changed | 28/132 | 19/132 | **0/132** |
| Mean input tokens per request at 500 agents | 157,300 | 44,907 | **42,074** |

The original routed 20/33 required-reuse trials correctly at two agents and 11/33 at 500. The fix scored 33/33 at both sizes. In the model-free 500-agent check, the bounded ranker surfaced the intended agent in 40/44 placements. Newest eight surfaced it in 22/44, and the ranker without reminder evidence surfaced it in 33/44. [Saved main trials](evals/results/live-provider-5c3b83f.json) · [Offline experiment A](evals/results/offline-experiments-23a2f51.md)

### Interim rerun and grading changes

The later 44-case fix rerun scored 497/528 on routing and 3/132 early changes. Its 471/528 is a **legacy scripted outcome check** that could pass a new task on executor success alone. The current evaluator reports retrieval, routing, execution, user-visible delivery, appropriate and unnecessary clarification, unintended writes and combined success separately, with observed, reconstructed or unavailable provenance. The c13 audit tightened delivery and requires runtime completion for the combined grade. Delivery comparisons are valid within a run. The current grader accepts 2/11 historical executor outputs and 11/11 after the executor change. [Interim rerun](evals/results/live-provider-2909092-fix44.md) · [Grading audit](evals/results/grading-fixes-c13.md) · [Executor check](evals/executor_comparability.py)

## Stage 1 at `ccd1b8e` · Should search reformulate once?

Cells show fix → fix with reformulation. The blind cohort has six scenarios. [Pre-registration](evals/PREREGISTRATION.md) · [Decision and per-case results](evals/results/reformulation-decision-ccd1b8e.md)

| Cohort | Trials per version | Retrieved | Correct update / execution | Unnecessary asks | Unintended writes | Trials with extra agents |
|---|---:|---:|---:|---:|---:|---:|
| Original | 48 | 10 → 28 | 12 → 17 | 23 → 14 | 0 → 0 | 4 → 2 |
| Held-out | 48 | 18 → 40 | 18 → 26 | 10 → 16 | 12 → 7 | 0 → 0 |
| Blind | 36 | 23 → 30 | 16 → 22 | 8 → 4 | 7 → 6 | 0 → 0 |

**`REFORMULATE_SEARCH` stays off.** Correct updates rose by 8 in held-out trials and 6 in blind trials, clearing thresholds of 6 and 5. Unintended writes fell in both cohorts. The frozen grader counted 6 more held-out asks against a limit of 2.

**[Post-hoc audit](evals/results/stage1-grader-sensitivity-ccd1b8e.md).** Matching more question forms reversed the held-out comparison to 18 → 16. The effect on user burden remains uncertain. The original grades and rule stand. Enabling reformulation requires a new controlled run. Both versions paused the hedge reminder in all six haircut trials. Missing follow-ups left those grades unknown. Scoring the wrong writes as failures gives 41/132 → 57/132 combined.

The separate keyword safeguard allowed **0/16 correct writes** and **9/21 wrong writes** when probed through the real write tool. It remains off by default, with strict expected failures documenting its behavior. Keyword overlap can retrieve candidates but cannot authorize a write. [Guard audit](evals/results/guard-audit-1e31be7.md)

## Stage 2 at `ccd1b8e` · Final regression screen of the retained fix

This fix-only screen used a different matrix from the main comparison. The retained fix ran on all 44 cases at 10 and 500 agents with two repeats. It scored **172/176 routing**, **175/176 execution**, **164/176 delivery** and **160/176 combined**, with 44 appropriate clarifications, one unnecessary clarification and zero unintended writes. All four routing misses delivered a result, including one bike draft delivered after reuse alone. This screen used one model, a scripted executor and synthetic cases. [Stage 2 report and misses](evals/results/stage2-fix-ccd1b8e.md)

### What combined success misses

The frozen screen had 89 extra dispatches across 59 trials. Of 160 combined successes, 49 included extra dispatches or a failed scripted execution. With 500 helpers, `alice_childcare_invoice` passed on repeat 1 after 20 model calls, 8 dispatches and 9 visible messages. Repeat 2 failed after 25 calls, the overall maximum. [Dispatch counts and definitions](evals/results/dispatch-overhead-ccd1b8e.md)

### Offline re-score of the same journal

The [offline re-score](evals/results/stage2-offline-regrade-ccd1b8e.md) corrects four missed confirmations involving a time abbreviation or a parenthetical reminder description. Routing and execution stay at 172/176 and 175/176. Delivery rises to 168/176 and combined success to 164/176. The recorded results above remain the frozen grades.

## Changes after the frozen runs

**Production changes are post-evaluation fixes, verified offline only.** The paid runs at `ccd1b8e` did not cover either change. Commit `03c9854` preserves a final clarification after an acknowledgement when the search budget is exhausted. After a single successful search, an earlier acknowledgement can still hide a plain-text follow-up question; a strict xfail test documents this gap. Commit `476b1af` rejects malformed reminder IDs before storage. See the [search tests](tests/test_routing_runtime.py) and [reminder tests](tests/test_upstream_runtime.py).

## Reproducibility and spend

The offline suite reports **190 passed, 8 xfailed**. Reproduce candidate recall with `python -m evals.run offline --experiments`. Resuming checks source and case fingerprints. Paid runs use a detached checkout and `--max-cost`. An earlier 269-trial run lacked a fixed source snapshot. We excluded it and reran from a frozen checkout. [Evaluator guide](evals/README.md)

Recorded spend totals **$23.19 computed from tokens** at $0.10/M input and $0.50/M output. That includes $21.51 before the two frozen stages (including $2.64 for the excluded run), $1.03 for Stage 1 and $0.65 for Stage 2. The provider reported $0. [Cost and archive details](evals/README.md#saved-haiku-runs-and-calibrated-estimates)

## Known limitations and next steps

- **Bind confirmation to one reminder.** The retained fix wrote to the wrong aquarium and perennials reminders in all six trials of each case. Ownership checks were satisfied because the selected agents owned those other reminders. Show the exact reminder and requested change for confirmation when more than one candidate is plausible, then bind confirmation to the reminder ID, operation and record version. This workflow is still missing. [Stage 1 traces](evals/results/reformulation-decision-ccd1b8e.md#what-the-held-out-traces-show)
- **Deliver follow-up questions after a successful search.** On both user turns and callbacks, an earlier acknowledgement can hide a plain-text clarification after a single successful search. [Regression test](tests/test_routing_runtime.py)
- **Carry the user request through callbacks.** Each callback starts with a fresh eight-call interaction budget, so one request can keep dispatching across callbacks. Introduce one root-request budget shared across callbacks and stop redispatch when a callback adds no new information. [Batch manager](server/agents/execution_agent/batch_manager.py)
- **Make roster migration reversible.** The [current store](server/services/execution/roster.py) rewrites a legacy list as an object in place. The original loader at `5b5f635:server/services/execution/roster.py` only accepts lists. A code rollback would therefore see an empty roster. A reverse conversion and a rollback test are still needed.
- **Test delegation with a real executor.** The [scripted executor](evals/README.md#what-a-live-trial-measures) could return the expected deliverable for unrelated instructions. An [offline control](tests/test_live_eval.py) tests this and an optional lexical filter.

[Design notes](DESIGN.md) · [Evaluator guide](evals/README.md)
