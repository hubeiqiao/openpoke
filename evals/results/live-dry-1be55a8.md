# Routing and task completion

```text
Dry run (scripted, zero provider calls) · anthropic/claude-haiku-5.5 · 60 trials
Scripted interactions observed · 192 calls
Estimate · anthropic/claude-haiku-5.5 · 60 trials · 407 calls · 3,054,451 input / 82,867 output tokens · $0.3469 · $0.1/M input, $0.5/M output
upstream · routing 20/20 · outcome 20/20 · clarification follow-ups 4
last8 · routing 20/20 · outcome 20/20 · clarification follow-ups 4
fix · routing 20/20 · outcome 20/20 · clarification follow-ups 4
Case/size pairs, routing · 0 improved · 0 regressed · 20 unchanged
Case/size pairs, outcome · 0 improved · 0 regressed · 20 unchanged
```

Each cell shows routing / outcome pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | upstream | last8 | fix | Routing change | Outcome change |
|---|---:|---:|---:|---:|---|---|
| `pause_sump_pump` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_sump_pump` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_alice_orthotics` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_alice_orthotics` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `resume_mahjong_dues` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `resume_mahjong_dues` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `landlord_threads_no_overlap` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `landlord_threads_no_overlap` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `alice_childcare_invoice` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `alice_childcare_invoice` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `kayak_waiver_reply` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `kayak_waiver_reply` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_bike_tuneup` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_bike_tuneup` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `ambiguous_alice_form` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `ambiguous_alice_form` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `ambiguous_dentist_reminder` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `ambiguous_dentist_reminder` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
