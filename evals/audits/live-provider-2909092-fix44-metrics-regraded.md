# Independent metrics regrade

Source `live-provider-2909092-fix44.json`.

| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Unintended writes | Combined | Legacy combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | ambiguous | 132 | — | 129/132 | 129/132 | 129/132 | — | 0/3 | 129/132 |
| fix | new_task | 132 | — | 104/132 | 131/132 | 32/132 | — | 0/112 | 81/132 |
| fix | preferred_reuse | 132 | — | 132/132 | 130/132 | 130/132 | — | 0/2 | 129/132 |
| fix | required_reuse | 132 | — | 132/132 | 132/132 | 132/132 | — | — | 132/132 |

Pass counts are over trials with known evidence. Unintended writes are total committed off-target mutations over trials with a write log. A dash marks a metric with no applicable or recorded evidence. Historical combined is the saved outcome. New combined requires all applicable stage checks and an observed clean write log.

Archived delivery attribution uses recognizable fixture text from the deterministic executor when available. The saved reports lack callback timing, so ambiguous attribution is recorded as unknown.
