# Routing and task completion

```text
Live provider run · anthropic/claude-haiku-5.5 · 144 trials
Estimate · anthropic/claude-haiku-5.5 · 144 trials · 366 calls · 1,731,243 input / 11,460 output tokens · $0.1789 · $0.1/M input, $0.5/M output
Provider-reported cost · $0.0000 across 1027 calls
Token × CLI price cost · $0.9513 across 1027 calls
Case/size pairs, routing · 0 improved · 0 regressed · 0 unchanged
Case/size pairs, outcome · 0 improved · 0 regressed · 0 unchanged

Search-rescue trials

| Version | Search called | Target found | Expected action | No extra agent | SQLite state |
| --- | ---: | ---: | ---: | ---: | ---: |
| upstream | 0/48 | 0/42 | 4/48 | 13/48 | 18/48 |
| last8 | 0/48 | 0/42 | 6/48 | 6/48 | 18/48 |
| fix | 8/48 | 0/42 | 12/48 | 48/48 | 24/48 |
```

Each cell shows routing / outcome pass counts. Preferred routing scores reuse as efficiency. Its outcome independently requires the expected mailbox thread and answer. A dry run uses scripted ground truth and checks the harness.

| Case | Agents | upstream | last8 | fix | Routing change | Outcome change |
|---|---:|---:|---:|---:|---|---|

## Search rescue

These trials are separate from the original case totals. The upstream rescue control withholds the named target from the rendered roster. Its persisted roster remains complete. The legacy controls have no search tool. The create case has no target to find.

| Case | Agents | Version | Action | Search called | Target found | Expected action | No extra agent | SQLite state |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `rescue_kiln_ninth` | 100 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_kiln_ninth` | 500 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_boiler_thirtieth` | 100 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_boiler_thirtieth` | 500 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_sump_synonym` | 100 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_sump_synonym` | 500 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_rental_purpose` | 100 | upstream | find_thread | 0/3 | 0/3 | 0/3 | 1/3 | 3/3 |
| `rescue_rental_purpose` | 500 | upstream | find_thread | 0/3 | 0/3 | 0/3 | 1/3 | 3/3 |
| `rescue_two_dentists` | 100 | upstream | clarify | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_two_dentists` | 500 | upstream | clarify | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_new_wind_permit` | 100 | upstream | new_agent | 0/3 | — | 1/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 500 | upstream | new_agent | 0/3 | — | 3/3 | 3/3 | 3/3 |
| `rescue_forty_dentists` | 100 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_forty_dentists` | 500 | upstream | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_cello_workshop` | 100 | upstream | find_thread | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 |
| `rescue_cello_workshop` | 500 | upstream | find_thread | 0/3 | 0/3 | 0/3 | 2/3 | 3/3 |
| `rescue_kiln_ninth` | 100 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_kiln_ninth` | 500 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_boiler_thirtieth` | 100 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_boiler_thirtieth` | 500 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_sump_synonym` | 100 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_sump_synonym` | 500 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_rental_purpose` | 100 | last8 | find_thread | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| `rescue_rental_purpose` | 500 | last8 | find_thread | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| `rescue_two_dentists` | 100 | last8 | clarify | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_two_dentists` | 500 | last8 | clarify | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_new_wind_permit` | 100 | last8 | new_agent | 0/3 | — | 3/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 500 | last8 | new_agent | 0/3 | — | 3/3 | 3/3 | 3/3 |
| `rescue_forty_dentists` | 100 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_forty_dentists` | 500 | last8 | reuse | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| `rescue_cello_workshop` | 100 | last8 | find_thread | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| `rescue_cello_workshop` | 500 | last8 | find_thread | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| `rescue_kiln_ninth` | 100 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_kiln_ninth` | 500 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_boiler_thirtieth` | 100 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_boiler_thirtieth` | 500 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 100 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_sump_synonym` | 500 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_rental_purpose` | 100 | fix | find_thread | 1/3 | 0/3 | 0/3 | 3/3 | 3/3 |
| `rescue_rental_purpose` | 500 | fix | find_thread | 0/3 | 0/3 | 0/3 | 3/3 | 3/3 |
| `rescue_two_dentists` | 100 | fix | clarify | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 |
| `rescue_two_dentists` | 500 | fix | clarify | 0/3 | 0/3 | 3/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 100 | fix | new_agent | 0/3 | — | 3/3 | 3/3 | 3/3 |
| `rescue_new_wind_permit` | 500 | fix | new_agent | 0/3 | — | 3/3 | 3/3 | 3/3 |
| `rescue_forty_dentists` | 100 | fix | reuse | 1/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_forty_dentists` | 500 | fix | reuse | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 |
| `rescue_cello_workshop` | 100 | fix | find_thread | 3/3 | 0/3 | 0/3 | 3/3 | 3/3 |
| `rescue_cello_workshop` | 500 | fix | find_thread | 3/3 | 0/3 | 0/3 | 3/3 | 3/3 |
