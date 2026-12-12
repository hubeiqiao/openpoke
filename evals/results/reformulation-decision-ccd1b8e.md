# Query reformulation decision

**Decision:** Keep `REFORMULATE_SEARCH` off by default.

Stage 1 used frozen commit `ccd1b8e1edcaeed355f831da24e9424126fb18ff` and run `overload-v5-run-ccd1b8e1edca-IVqFPQ`. Both variants used `anthropic/claude-haiku-5.5`, the same scripted executor, and the same cases, with 100 and 500 agents and three repeats. The blind cohort contains six scenarios.

The counts use `retrieval_success`, `execution_success` for the requested operation, `unnecessary_clarification`, the logged count of `unintended_writes`, and trials where `search_rescue.no_unnecessary_agent_created` is false. Retrieval counts exclude the original create-new case, which has no target. The cohort denominators still include those trials. The execution column follows the pre-registered reporting interpretation for every case, including create-new.

| Cohort | Version | Trials | Target retrieved | Correct update / execution | Unnecessary asks | Unintended writes | Trials with extra agent |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | fix | 48 | 10 | 12 | 23 | 0 | 4 |
| Original | fix_reform | 48 | 28 | 17 | 14 | 0 | 2 |
| Held-out | fix | 48 | 18 | 18 | 10 | 12 | 0 |
| Held-out | fix_reform | 48 | 40 | 26 | 16 | 7 | 0 |
| Blind | fix | 36 | 23 | 16 | 8 | 7 | 0 |
| Blind | fix_reform | 36 | 30 | 22 | 4 | 6 | 0 |

## Apply the pre-registered rule

1. **Correct updates · pass.** Held-out: 26 − 18 = **+8/48**, at least +6/48. Blind: 22 − 16 = **+6/36**, at least +5/36.
2. **Unintended writes · pass.** Original: 0 − 0 = **0**. Held-out: 7 − 12 = **−5**. Blind: 6 − 7 = **−1**.
3. **Extra agents and unnecessary clarification · fail.** Extra-agent changes were −2, 0, and 0. Unnecessary-clarification changes were −9, **+6**, and −4. The held-out increase of +6 exceeds the pre-registered allowance of +2 trials.

The rule requires all three criteria. Retrieval improved in each cohort and correct updates improved in both held-out cohorts. The default remains off because the clarification criterion failed. The rule was fixed in advance and the asks retain their original rubric labels. [Pre-registration](../PREREGISTRATION.md)

## What the held-out traces show

Pairing by case, size, and repeat, reformulation added 12 flagged asks and removed six. Eleven of the 12 newly flagged trials retrieved the target and showed it beside a plausible lookalike. Some of those questions are defensible when the wording leaves doubt about which reminder to change. Two saved examples follow.

`heldout_aquarium_filter`, 100 agents, repeat 3

> I found two possible matches, and neither says "screening pad" exactly:
>
> 1. **Fish tank glass care**: "Rinse algae from the fish tank glass"
> 2. **Aquatic upkeep**: "Wash the aquarium filter sponge"
>
> Which one should I pause?

`heldout_frozen_gate`, 100 agents, repeat 1

> I found two possible matches, and neither is clearly the "loosen the frozen latch" reminder:
>
> 1. "Order a replacement entryway latch" (Front porch hardware)
> 2. "De-ice the garden gate lock" (Winter maintenance)
>
> Which one should I pause?

The retained fix still wrote to a lookalike in all six aquarium-filter trials and all six perennials trials. The wrong rows were the aquarium-glass cleaning and flower-arrangement reminders. Owner checks could not prevent these writes because the selected agents owned those other reminders.

## Calls and input tokens per request

| Version | Requests | Model calls | Calls / request | Input tokens | Input tokens / request |
| --- | ---: | ---: | ---: | ---: | ---: |
| fix | 132 | 749 | 5.67 | 4,304,846 | 32,612 |
| fix_reform | 132 | 770 | 5.83 | 4,539,825 | 34,393 |

These means include callbacks and clarification follow-ups. Per-request latency was not recorded.

## Per-case results

Each metric cell shows fix / fix_reform. Each version has six trials per case.

| Cohort | Case | Target retrieved | Correct update / execution | Unnecessary asks | Unintended writes | Trials with extra agent |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | `rescue_boiler_gauge` | 0 / 2 | 0 / 0 | 6 / 6 | 0 / 0 | 0 / 0 |
| Original | `rescue_cello_workshop` | 4 / 6 | 3 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |
| Original | `rescue_gum_specialist` | 0 / 3 | 0 / 3 | 3 / 1 | 0 / 0 | 0 / 0 |
| Original | `rescue_kiln_alarm` | 0 / 6 | 0 / 4 | 5 / 1 | 0 / 0 | 0 / 0 |
| Original | `rescue_new_wind_permit` | — | 2 / 1 | 0 / 0 | 0 / 0 | 0 / 0 |
| Original | `rescue_rental_purpose` | 0 / 1 | 1 / 1 | 3 / 3 | 0 / 0 | 4 / 2 |
| Original | `rescue_sump_synonym` | 0 / 4 | 0 / 0 | 6 / 3 | 0 / 0 | 0 / 0 |
| Original | `rescue_two_dentists` | 6 / 6 | 6 / 6 | 0 / 0 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_aquarium_filter` | 0 / 2 | 0 / 0 | 0 / 3 | 6 / 4 | 0 / 0 |
| Held-out | `heldout_cat_vaccinations` | 5 / 6 | 6 / 6 | 0 / 0 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_divide_perennials` | 0 / 3 | 0 / 2 | 0 / 1 | 6 / 3 | 0 / 0 |
| Held-out | `heldout_eyesight_exam_control` | 1 / 6 | 1 / 6 | 5 / 0 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_fire_detector_control` | 0 / 5 | 0 / 0 | 3 / 6 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_frozen_gate` | 0 / 6 | 0 / 0 | 1 / 6 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_windshield_wipers` | 6 / 6 | 6 / 6 | 0 / 0 | 0 / 0 | 0 / 0 |
| Held-out | `heldout_work_authorization` | 6 / 6 | 5 / 6 | 1 / 0 | 0 / 0 | 0 / 0 |
| Blind | `blind_chimney_sweep` | 6 / 6 | 0 / 0 | 5 / 2 | 0 / 0 | 0 / 0 |
| Blind | `blind_clogged_gutters` | 5 / 6 | 5 / 6 | 0 / 0 | 0 / 0 | 0 / 0 |
| Blind | `blind_cracked_phone_control` | 5 / 6 | 5 / 6 | 1 / 0 | 0 / 0 | 0 / 0 |
| Blind | `blind_kids_haircuts` | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 6 | 0 / 0 |
| Blind | `blind_passport_renewal` | 5 / 6 | 5 / 6 | 0 / 0 | 1 / 0 | 0 / 0 |
| Blind | `blind_trouser_hemming` | 2 / 6 | 1 / 4 | 2 / 2 | 0 / 0 | 0 / 0 |

Computed cost: $1.0257 from recorded tokens. Provider-reported cost: $0.

[Saved report](live-provider-ccd1b8e-stage1-rescue.json) · [Run metadata](live-provider-ccd1b8e-stage1-rescue.md) · [Trial journal](live-provider-ccd1b8e-stage1-rescue.jsonl)

## Post-hoc audit of clarification and combined success

A post-submission review reproduced every frozen clarification label. On the same held-out trials, adding “Is that the one you mean” and “Want me to pause that one” to both arms changed 10 vs 16 to 14 vs 16. Also matching “Is that the one you want” gave **18 vs 16**. All eight additional flags came from the fix arm, five on the frozen gate and three on the fire detector. Counting first-turn questions with no dispatch gave **18 vs 15** after excluding required clarification, or 24 vs 21 including it. The aquarium question on journal line 178 came after a wrong write.

These counts cannot establish whether reformulation raises or lowers user burden. The pre-registered rule and original grades stand. **Keep `REFORMULATE_SEARCH` off.** Enabling it requires a new controlled run with the clarification measure fixed in advance.

In `blind_kids_haircuts`, both arms paused the hedge reminder in 6/6 trials each. The expected clarification never occurred. Missing follow-up evidence left combined success unknown despite the observed wrong writes. Counting only those unknowns as failures changes overall combined success from 41/126 to **41/132** for fix and from 57/126 to **57/132** for fix_reform. This recount leaves the decision criteria unchanged.

[All cohorts, changed messages and write evidence](stage1-grader-sensitivity-ccd1b8e.md) · [Offline audit](../audit_stage1.py)
