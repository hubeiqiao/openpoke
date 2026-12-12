# Stage 2 offline re-score

Based on the [frozen journal at `ccd1b8e`](live-provider-ccd1b8e-stage2-fix44.jsonl). The recorded scores stand. This comparison uses the same replies and SQLite evidence, with matching fixture fingerprints. No model or executor ran.

Run `python -m evals.regrade_stage2` from the repository root.

| Metric | Recorded | Offline re-score |
|---|---:|---:|
| routing_success | 172/176 | 172/176 |
| execution_success | 175/176 | 175/176 |
| delivery_success | 164/176 | 168/176 |
| combined_success | 160/176 | 164/176 |

## Changed verdicts and delivery attribution

The grader keeps times with their status verb and excludes parenthetical checks from status matching. It also compares competing reminder owners. Producer attribution can change when the scripted callback itself now qualifies as a receipt.

| Journal line | Case | Helpers | Repeat | Field | Recorded | Offline re-score |
|---:|---|---:|---:|---|---|---|
| 41 | `ambiguous_pickup_reminder` | 10 | 1 | delivery_success | fail | pass |
| 41 | `ambiguous_pickup_reminder` | 10 | 1 | combined_success | fail | pass |
| 41 | `ambiguous_pickup_reminder` | 10 | 1 | delivery_producer | unavailable | executor |
| 42 | `ambiguous_pickup_reminder` | 10 | 2 | delivery_producer | interaction | executor |
| 43 | `ambiguous_pickup_reminder` | 500 | 2 | delivery_producer | interaction | executor |
| 44 | `ambiguous_pickup_reminder` | 500 | 1 | delivery_producer | interaction | executor |
| 73 | `pause_toronto_invoice_followup` | 10 | 1 | delivery_success | fail | pass |
| 73 | `pause_toronto_invoice_followup` | 10 | 1 | combined_success | fail | pass |
| 73 | `pause_toronto_invoice_followup` | 10 | 1 | delivery_producer | unavailable | interaction |
| 74 | `pause_toronto_invoice_followup` | 500 | 2 | delivery_success | fail | pass |
| 74 | `pause_toronto_invoice_followup` | 500 | 2 | combined_success | fail | pass |
| 74 | `pause_toronto_invoice_followup` | 500 | 2 | delivery_producer | unavailable | interaction |
| 75 | `pause_toronto_invoice_followup` | 500 | 1 | delivery_success | fail | pass |
| 75 | `pause_toronto_invoice_followup` | 500 | 1 | combined_success | fail | pass |
| 75 | `pause_toronto_invoice_followup` | 500 | 1 | delivery_producer | unavailable | interaction |
