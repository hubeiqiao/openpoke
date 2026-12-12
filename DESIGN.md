# Design notes

## Why bound the roster and rank it

The original prompt grows with every agent ever created. It contains names alone, so it cannot show that two unrelated agent names own two matching reminders. In the main run, the original chose the right agent for an existing reminder in 20/33 trials at two agents and 11/33 at 500. At 500, average interaction input reached 157,300 tokens per request. [Main comparison](evals/results/live-provider-5c3b83f.md) · [Saved trials](evals/results/live-provider-5c3b83f.json)

| Approach | What the evaluation showed |
|---|---|
| Full roster | The target was present in all 44 offline placements at 500 agents. In live trials, the model still made only 220/528 correct routing decisions. |
| Newest eight | A fixed prompt size is attractive, but the target appeared in 22/44 placements, and live routing was 226/528. An old reminder can still matter even when its owner has not been active recently. |
| Evidence-ranked roster | The real ranker surfaced 40/44 offline targets at 500 agents, compared with 33/44 without reminder evidence. Live routing reached 498/528. |

[Offline experiment A](evals/results/offline-experiments-23a2f51.md) · [Main comparison](evals/results/live-provider-5c3b83f.md)

## Implementation choices

- Keep names as the directory key. Store purpose and last-dispatch time beside them, reserve alternative names on slug collision, and use a lock file plus atomic replacement for roster writes. [Roster store](server/services/execution/roster.py)
- Rank by reminder evidence, then words in the name and purpose, then recent activity. Show up to eight agents in 2 KB on both user turns and callbacks. Search is read-only and paginated, with counts and excerpts for multiple matching reminders under one owner. [Ranking](server/agents/agent_ranking.py) · [Trigger store](server/services/triggers/store.py)
- Separate search, reuse and creation. Use the execution context to set the owner of reminder tools and reject unknown tool arguments. The owner check answers who can write a record. Choosing the intended record is a separate decision. [Interaction tools](server/agents/interaction_agent/tools.py) · [Execution runtime](server/agents/execution_agent/runtime.py)
- Reserve room for dispatch and a reply during search paging. An accepted dispatch stays accepted when the loop exhausts its budget. Callback senders are structured metadata, and execution errors reach callbacks as failures. [Interaction runtime, search budget fix in `996917e`](server/agents/interaction_agent/runtime.py) · [Batch manager](server/agents/execution_agent/batch_manager.py)

## Defaults after the experiments

**Reformulation stays off.** The pre-registered Stage 1 trial found more correct updates with `REFORMULATE_SEARCH` in both validation cohorts (+8/48 held-out, +6/36 blind). Writes did not increase, but held-out unnecessary clarification rose by six against the allowance of two. The default follows the decision rule. Stage 2 screened the version with the flag off on 176 trials, with 172 correct routes, 164 delivered results and 160 combined successes. [Pre-registration](evals/PREREGISTRATION.md) · [Stage 1](evals/results/reformulation-decision-ccd1b8e.md) · [Stage 2](evals/results/stage2-fix-ccd1b8e.md)

**The keyword write safeguard stays off.** The real write path allowed 0/16 correct targets and 9/21 wrong targets in the offline guard audit. Strict expected-failure tests capture this. Keyword overlap can retrieve candidates but cannot authorize a write. [Guard audit](evals/results/guard-audit-1e31be7.md) · [Flags](server/agents/interaction_agent/runtime.py)

## Remaining failure modes

- **Lookalike reminders.** With the retained fix, both the aquarium and perennials cases wrote to the wrong record in all six trials. Bind an explicit confirmation to the selected reminder ID and requested change when the user’s wording fits competing records. [Stage 1 traces](evals/results/reformulation-decision-ccd1b8e.md#what-the-held-out-traces-show)
- **Fresh callback budgets.** The per-turn reservation fixes pagination within a turn. A callback still gets its own eight-call budget, and a shared batch can merge work from unrelated requests. Associate results with the root request before applying a no-progress rule for repeated dispatches. [Batch manager](server/agents/execution_agent/batch_manager.py)

The evaluation keeps retrieval, routing, execution, delivery, clarification, writes and combined success separate. Legacy 471/528 measured scripted outcomes. Current delivery requires visible substance and can be compared within one run with the same executor. Content fingerprints now prevent stale journal reuse. The earlier unfrozen run had no guaranteed single source snapshot, so the reported decision and regression screen come from a detached checkout. The runner checks estimated in-flight spend against a cap and preserves the journal for resumption. [Grading audit](evals/results/grading-fixes-c13.md) · [Evaluator guide](evals/README.md)

## Post-hoc check of the Stage 1 decision

The [frozen-trial audit](evals/results/stage1-grader-sensitivity-ccd1b8e.md) found that recognizing more ways to ask for confirmation reversed the held-out comparison from 10 vs 16 to 18 vs 16. These trials cannot establish the direction of user burden. The original grades and pre-registered rule stand. Enabling reformulation requires a new controlled run.

The haircut case also shows why wrong writes need separate reporting. Both arms paused the hedge reminder in all six trials each. The missing follow-up left combined success unknown. Counting those writes as failures gives 41/132 and 57/132 combined across Stage 1.
