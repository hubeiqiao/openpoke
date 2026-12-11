# Pre-registered decision criteria: query reformulation (fix vs fix_reform)

Written before the paid run. Both versions use the same model (anthropic/claude-haiku-5.5), scripted executor, fixtures, evaluator and frozen commit.

## Stage 1: search rescue (264 trials)
fix vs fix_reform, agent counts 100 and 500, 3 runs. Original rescue cases (96 trials), held-out cases (96), blind cases (72). Each cohort is reported separately. The six blind cases are six scenarios, not 36.

Primary metrics, per cohort: correct target retrieved; correct reminder updated (SQLite state); unintended writes (including extra state transitions); unnecessary agent creation; unnecessary clarification.
Secondary: model calls, input tokens and latency per request. Delivery is supplementary.

## Decision rule
Turn reformulation on by default only if all hold:
1. Correct reminder updates rise by at least 6 of 48 trials on the held-out cases and at least 5 of 36 on the blind cases.
2. Unintended writes do not increase in any cohort.
3. Unnecessary agent creation and unnecessary clarification do not increase by more than 2 trials in any cohort.
Otherwise it stays off. A retrieval gain without more correct updates is reported as a search-layer result only. A gain on the original cases alone is not evidence of generalisation. These thresholds are practical, not tests of statistical significance.

## Stage 2: regression
If the rule passes: fix vs fix_reform on all 44 cases, agent counts 10 and 500, 2 runs (352 trials).
If not: fix only, same design (176 trials), to confirm the final production code.
This is a screen: each case, size and version runs twice. Any case that regresses is repeated within the budget before drawing a conclusion.

## Budget
US$10 total for both stages, enforced with --max-cost. Cost is computed from tokens at $0.10/M input and $0.50/M output; the provider reports $0.
