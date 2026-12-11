# Routing and task completion

```text
Live provider run · anthropic/claude-haiku-5.5 · 156 trials
Estimate · anthropic/claude-haiku-5.5 · 156 trials · 468 calls · 2,063,106 input / 20,336 output tokens · $0.2165 · $0.1/M input, $0.5/M output
Provider-reported cost · $0.0000 across 1893 calls
Token × CLI price cost · $1.5355 across 1893 calls
upstream · routing 35/52 · outcome 28/52 · clarification follow-ups 0
last8 · routing 35/52 · outcome 24/52 · clarification follow-ups 0
fix · routing 44/52 · outcome 37/52 · clarification follow-ups 0
Case/size pairs, routing · 13 improved · 4 regressed · 35 unchanged
Case/size pairs, outcome · 15 improved · 6 regressed · 31 unchanged
```

Each cell shows routing / outcome pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | upstream | last8 | fix | Routing change | Outcome change |
|---|---:|---:|---:|---:|---|---|
| `pause_toronto_invoice_followup` | 2 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_toronto_invoice_followup` | 10 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_toronto_invoice_followup` | 100 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `pause_toronto_invoice_followup` | 500 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `resume_orchard_shift` | 2 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `resume_orchard_shift` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `resume_orchard_shift` | 100 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `resume_orchard_shift` | 500 | 0/1 / 0/1 | 1/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `new_piano_tuning` | 2 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_piano_tuning` | 10 | 1/1 / 0/1 | 1/1 / 0/1 | 1/1 / 0/1 | unchanged | unchanged |
| `new_piano_tuning` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 0/1 | unchanged | regressed |
| `new_piano_tuning` | 500 | 1/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | improved |
| `new_stroller_donation` | 2 | 1/1 / 1/1 | 1/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_stroller_donation` | 10 | 1/1 / 1/1 | 1/1 / 0/1 | 1/1 / 0/1 | unchanged | regressed |
| `new_stroller_donation` | 100 | 1/1 / 1/1 | 1/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_stroller_donation` | 500 | 1/1 / 0/1 | 1/1 / 1/1 | 1/1 / 0/1 | unchanged | unchanged |
| `new_emergency_kit` | 2 | 1/1 / 1/1 | 1/1 / 1/1 | 0/1 / 0/1 | regressed | regressed |
| `new_emergency_kit` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_emergency_kit` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_emergency_kit` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 2 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_alice_volunteer_request` | 100 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `new_alice_volunteer_request` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `new_tree_planting_permit` | 2 | 1/1 / 1/1 | 1/1 / 0/1 | 0/1 / 0/1 | regressed | regressed |
| `new_tree_planting_permit` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_tree_planting_permit` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 0/1 | unchanged | regressed |
| `new_tree_planting_permit` | 500 | 1/1 / 1/1 | 1/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_bike_tuneup` | 2 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_bike_tuneup` | 10 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `new_bike_tuneup` | 100 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_bike_tuneup` | 500 | 0/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | improved | improved |
| `new_group_train` | 2 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_group_train` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_group_train` | 100 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_group_train` | 500 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_alice_warehouse_draft` | 2 | 0/1 / 0/1 | 0/1 / 0/1 | 0/1 / 0/1 | unchanged | unchanged |
| `new_alice_warehouse_draft` | 10 | 1/1 / 0/1 | 1/1 / 0/1 | 1/1 / 0/1 | unchanged | unchanged |
| `new_alice_warehouse_draft` | 100 | 1/1 / 0/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | improved |
| `new_alice_warehouse_draft` | 500 | 1/1 / 0/1 | 0/1 / 0/1 | 1/1 / 0/1 | unchanged | unchanged |
| `new_quarterly_report_recipients` | 2 | 1/1 / 1/1 | 1/1 / 0/1 | 0/1 / 0/1 | regressed | regressed |
| `new_quarterly_report_recipients` | 10 | 1/1 / 0/1 | 1/1 / 0/1 | 0/1 / 0/1 | regressed | unchanged |
| `new_quarterly_report_recipients` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_quarterly_report_recipients` | 500 | 0/1 / 0/1 | 1/1 / 1/1 | 1/1 / 1/1 | improved | improved |
| `new_pet_insurance` | 2 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_pet_insurance` | 10 | 1/1 / 1/1 | 0/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_pet_insurance` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_pet_insurance` | 500 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_harbour_brunch` | 2 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_harbour_brunch` | 10 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_harbour_brunch` | 100 | 1/1 / 1/1 | 1/1 / 1/1 | 1/1 / 1/1 | unchanged | unchanged |
| `new_harbour_brunch` | 500 | 1/1 / 1/1 | 1/1 / 0/1 | 1/1 / 1/1 | unchanged | unchanged |
