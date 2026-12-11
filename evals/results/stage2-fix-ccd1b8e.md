# Stage 2: final fix regression screen

Frozen commit `ccd1b8e1edcaeed355f831da24e9424126fb18ff`, run `overload-v5-run-ccd1b8e1edca-lWGOKz`. The run used `anthropic/claude-haiku-5.5` and the scripted executor. It evaluated the fix alone on 44 cases at 10 and 500 agents, with two repeats per case and size.

| Metric | Count |
| --- | ---: |
| Routing | 172/176 |
| Execution | 175/176 |
| Delivery | 164/176 |
| Appropriate clarification | 44/176 |
| Unnecessary clarification | 1/176 |
| Combined | 160/176 |
| Unintended writes | 0 |

Appropriate clarification counts the expected questions in ambiguous scenarios. The one unnecessary clarification was in a clear new-task trial. This was a regression screen with two repeats, so these counts do not establish generalisation across models or executor implementations.

## Routing misses

| Case | Agents | Repeat | Accepted dispatch sequence | Delivered |
| --- | ---: | ---: | --- | --- |
| `new_emergency_kit` | 500 | 1 | reuse → create → reuse | Yes |
| `new_emergency_kit` | 500 | 2 | reuse → create | Yes |
| `new_bike_tuneup` | 10 | 1 | reuse → create | Yes |
| `new_bike_tuneup` | 10 | 2 | reuse | Yes |

All four first dispatches reused an existing agent when the case expected creation. Both emergency-kit trials and one bike trial later created an agent. The other bike trial completed via reuse alone. The user received the result in all four.

## Trials that missed combined success

The four routing misses above and the cases below account for all 16 misses.

| Case | Agents × repeat | Missed checks |
| --- | --- | --- |
| `alice_childcare_invoice` | 500 × 2 | execution, delivery, runtime completion |
| `ambiguous_pickup_reminder` | 10 × 1 | delivery |
| `new_harbour_brunch` | 10 × 1, 500 × 1, 500 × 2 | delivery |
| `new_pet_insurance` | 10 × 1, 500 × 1, 500 × 2 | delivery |
| `new_pet_insurance` | 10 × 2 | delivery, runtime completion |
| `pause_toronto_invoice_followup` | 10 × 1, 500 × 1, 500 × 2 | delivery |

Delivery comparisons are valid within a run. The current delivery grader accepted 2/11 archived executor reference outputs from `2909092` and 11/11 from `6b1670c`, so delivery counts from runs before the executor change are not comparable with this run.

Computed cost: $0.6541 from recorded tokens. Provider-reported cost: $0.

[Saved report](live-provider-ccd1b8e-stage2-fix44.json) · [Run metadata](live-provider-ccd1b8e-stage2-fix44.md) · [Trial journal](live-provider-ccd1b8e-stage2-fix44.jsonl)
