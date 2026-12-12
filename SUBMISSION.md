# Execution agent overload in OpenPoke

OpenPoke keeps a helper agent for every job. On every message, the interaction agent sees all of them by name alone. After months of use, that can mean hundreds of names with no indication of who owns a reminder. Given “Pause my dentist reminder” with two matching reminders, the original paused one without asking in all 12 trials. The fix asked in all 12. Across the 11 ambiguous cases, early changes fell from 52 to 5 of 132. [Main run and initial-turn SQLite snapshots](evals/results/live-provider-5c3b83f.json)

The original put every helper name in every prompt. An unknown name silently created a helper, growing the roster for the next request. With explicit creation, required-reuse trials that created a helper fell from 46/132 to 0/132. Showing only the newest eight yielded 85/132. [Creation and routing by task](evals/results/dispatch-overhead-ccd1b8e.md)

## What changed

The interaction agent sees up to eight helpers in a 2 KB block, on user turns and callbacks. A matching reminder ranks first, followed by words in the agent’s name and purpose, then recent use. The prompt includes short reminder excerpts and a count so it can show competing reminders under one owner. Search pages through the rest of the directory.

Reuse, search and creation have separate tools. An unknown name on a reuse call returns suggestions. Reminder writes take their owner from the execution context, and the runtime rejects extra arguments. Dispatch events distinguish attempted, accepted and completed work. [Ranking](server/agents/agent_ranking.py) · [Interaction tools](server/agents/interaction_agent/tools.py) · [Execution runtime](server/agents/execution_agent/runtime.py)

Search now reserves capacity for dispatch and a reply, and hitting the call limit after submission preserves the accepted result (`996917e`). Tool failures reach the callback as failures, and a corrected retry clears the matching unresolved error. Roster writes use a lock file and atomic replacement. [Interaction runtime](server/agents/interaction_agent/runtime.py) · [Roster store](server/services/execution/roster.py)

## What the evaluation showed

The main comparison used 44 cases, three versions, four roster sizes and three repeats for 1,584 trials with Haiku 5.5. Both early-change rows come from the SQLite snapshots for the initial turn. [Three-way report](evals/results/live-provider-5c3b83f.md)

| Metric | Original | Newest 8 | Fix |
|---|---:|---:|---:|
| Ambiguous request, a reminder changed before clarification | 52/132 | 48/132 | **5/132** |
| Ambiguous request, two or more reminders changed | 28/132 | 19/132 | **0/132** |
| Correct routing decisions | 220/528 (42%) | 226/528 (43%) | **498/528 (94%)** |
| Mean input tokens per request at 500 agents | 157,300 | 44,907 | **42,074** |

The original routed 20/33 required-reuse trials correctly at two agents and 11/33 at 500. The fix scored 33/33 at both sizes. In the model-free 500-agent check, the bounded ranker surfaced the intended agent in 40/44 placements. Newest eight surfaced it in 22/44, and the ranker without reminder evidence surfaced it in 33/44. [Saved main trials](evals/results/live-provider-5c3b83f.json) · [Offline experiment A](evals/results/offline-experiments-23a2f51.md)

The later 44-case fix rerun scored 497/528 on routing and 3/132 early changes. Its 471/528 is a **legacy scripted outcome check** that could pass a new task on executor success alone. The current evaluator reports retrieval, routing, execution, user-visible delivery, appropriate and unnecessary clarification, unintended writes and combined success separately, with observed, reconstructed or unavailable provenance. The c13 audit tightened delivery and requires runtime completion for the combined grade. Delivery comparisons are valid within a run. The current grader accepts 2/11 historical executor outputs and 11/11 after the executor change. [Interim rerun](evals/results/live-provider-2909092-fix44.md) · [Grading audit](evals/results/grading-fixes-c13.md) · [Executor check](evals/executor_comparability.py)

### Stage 1 · Should search reformulate once?

Both versions ran on frozen commit `ccd1b8e`. Each cell below shows fix → fix with reformulation. The blind cohort contains six scenarios. [Pre-registration](evals/PREREGISTRATION.md) · [Decision and per-case results](evals/results/reformulation-decision-ccd1b8e.md)

| Cohort | Trials per version | Retrieved | Correct update / execution | Unnecessary asks | Unintended writes | Trials with extra agents |
|---|---:|---:|---:|---:|---:|---:|
| Original | 48 | 10 → 28 | 12 → 17 | 23 → 14 | 0 → 0 | 4 → 2 |
| Held-out | 48 | 18 → 40 | 18 → 26 | 10 → 16 | 12 → 7 | 0 → 0 |
| Blind | 36 | 23 → 30 | 16 → 22 | 8 → 4 | 7 → 6 | 0 → 0 |

**`REFORMULATE_SEARCH` stays off.** Correct updates rose by 8 in the held-out cohort and 6 in the blind cohort, clearing the thresholds of 6 and 5. Unintended writes did not increase. Held-out unnecessary asks rose by 6 against a limit of 2, so the all-criteria rule failed. Many of those questions show the right reminder beside a plausible lookalike.

The separate keyword safeguard allowed **0/16 correct writes** and **9/21 wrong writes** when probed through the real write tool. It remains off by default, with strict expected failures documenting its behavior. Keyword overlap can retrieve candidates but cannot authorize a write. [Guard audit](evals/results/guard-audit-1e31be7.md)

### Stage 2 · Check the fix on its own

On the same frozen code, the fix ran on all 44 cases at 10 and 500 agents with two repeats. It scored **172/176 routing**, **175/176 execution**, **164/176 delivery** and **160/176 combined**, with 44 appropriate clarifications, one unnecessary clarification and zero unintended writes. All four routing misses delivered a result, including one bike draft delivered after reuse alone. This screen used one model, a scripted executor and synthetic cases. [Stage 2 report and misses](evals/results/stage2-fix-ccd1b8e.md)

### What combined success misses

The frozen screen had 89 extra dispatches across 59 trials. Of 160 combined successes, 49 included extra dispatches or a failed scripted execution. With 500 helpers, `alice_childcare_invoice` passed on repeat 1 after 20 model calls, 8 dispatches and 9 visible messages. Repeat 2 failed after 25 calls, the overall maximum. [Dispatch counts and definitions](evals/results/dispatch-overhead-ccd1b8e.md)

### Reproducibility and spend

The offline suite reports **151 passed, 6 xfailed** from `python -m pytest tests -q`. Run `python -m evals.run offline --experiments` to reproduce candidate recall, or `python scripts/build_report.py` to build the local results page from saved evidence. The evaluator uses source and case content fingerprints for resume, and the paid runner uses a detached checkout and `--max-cost` admission control. The earlier 269-trial run used a mutable working directory, so a single source snapshot cannot be guaranteed. It was excluded from reported trial results and the experiment was rerun from a frozen checkout. [Evaluator guide](evals/README.md)

Recorded spend totals **$23.19 computed from tokens** at $0.10/M input and $0.50/M output. That includes $21.51 before the two frozen stages (including $2.64 for the excluded run), $1.03 for Stage 1 and $0.65 for Stage 2. The provider reported $0. [Cost and archive details](evals/README.md#saved-haiku-runs-and-calibrated-estimates)

## What I’d do next

- **Bind confirmation to one reminder.** The retained fix wrote to the wrong aquarium and perennials reminders in all six trials of each case. Ownership checks were satisfied because the selected agents owned those other reminders. Show the exact reminder and requested change for confirmation when more than one candidate is plausible, then bind the confirmation to that record. [Stage 1 traces](evals/results/reformulation-decision-ccd1b8e.md#what-the-held-out-traces-show)
- **Carry the user request through callbacks.** Each callback starts with a fresh eight-call interaction budget, so one request can keep dispatching across callbacks. Correlate callbacks with the root request and stop redispatch when a callback adds no new information. [Batch manager](server/agents/execution_agent/batch_manager.py)

[Design notes](DESIGN.md) · [Evaluator guide](evals/README.md)
