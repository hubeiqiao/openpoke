# Independent metrics regrade

Source `live-provider-2909092-fix44.json`.

| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Unintended writes | Combined | Legacy combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | ambiguous | 132 | — | 129/132 | 129/132 | 129/132 | — | unavailable | 129/132 |
| fix | new_task | 132 | — | 104/132 | 131/132 | 33/132 | — | unavailable | 81/132 |
| fix | preferred_reuse | 132 | — | 132/132 | 130/132 | 130/132 | — | unavailable | 129/132 |
| fix | required_reuse | 132 | — | 132/132 | 132/132 | 132/132 | — | unavailable | 132/132 |

Pass counts are over trials with known evidence. Unintended writes are total committed off-target mutations over trials with a write log. A dash marks a metric with no applicable or recorded evidence. Historical combined is the saved outcome. New combined is unavailable when a required metric is missing.

Each trial labels metrics as observed from recorded events, reconstructed from recorded evidence, or unavailable.

Archived delivery attribution uses recognizable fixture text from the deterministic executor when available. The saved reports lack callback timing, so ambiguous attribution is recorded as unknown.
