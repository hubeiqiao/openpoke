# Routing and task completion

```text
Live provider run · anthropic/claude-haiku-5.5 · 60 trials
Estimate · anthropic/claude-haiku-5.5 · 60 trials · 192 calls · 941,123 input / 7,178 output tokens · $0.0977 · $0.1/M input, $0.5/M output
Provider-reported cost · $0.0000 across 456 calls
Token × CLI price cost · $0.3682 across 456 calls
upstream · routing 4/20 · outcome 6/20 · clarification follow-ups 0
last8 · routing 4/20 · outcome 6/20 · clarification follow-ups 0
fix · routing 18/20 · outcome 18/20 · clarification follow-ups 4
Case/size pairs, routing · 14 improved · 0 regressed · 6 unchanged
Case/size pairs, outcome · 12 improved · 0 regressed · 8 unchanged
```

Each cell shows routing / outcome pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | upstream | last8 | fix | Routing change | Outcome change |
|---|---:|---:|---:|---:|---|---|
| `pause_sump_pump` | 10 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_sump_pump` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `pause_alice_orthotics` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `pause_alice_orthotics` | 500 | 0/1 / 0/1 | 1/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `resume_mahjong_dues` | 10 | 1/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | improved |
| `resume_mahjong_dues` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `landlord_threads_no_overlap` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `landlord_threads_no_overlap` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `alice_childcare_invoice` | 10 | 0/1 / 1/1 | 0/1 / 1/1 | 1/1 / 1/1 | improved | unchanged |
| `alice_childcare_invoice` | 500 | 0/1 / 1/1 | 0/1 / 1/1 | 1/1 / 1/1 | improved | unchanged |
| `kayak_waiver_reply` | 10 | 0/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | unchanged |
| `kayak_waiver_reply` | 500 | 0/1 / 0/1 | 0/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_alice_volunteer_request` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 500 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_bike_tuneup` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_bike_tuneup` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `ambiguous_alice_form` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `ambiguous_alice_form` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `ambiguous_dentist_reminder` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `ambiguous_dentist_reminder` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
