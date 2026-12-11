# Independent metrics regrade

Source `live-provider-5c3b83f.json`.

| Version | Task type | Trials | Retrieval | Routing | Execution | Delivery | Unintended writes | Combined | Legacy combined |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fix | ambiguous | 132 | — | 127/132 | 127/132 | 127/132 | — | unavailable | 127/132 |
| fix | new_task | 132 | — | 107/132 | 127/132 | 26/132 | — | unavailable | 13/132 |
| fix | preferred_reuse | 132 | — | 132/132 | 132/132 | 132/132 | — | unavailable | 132/132 |
| fix | required_reuse | 132 | — | 132/132 | 108/132 | 116/132 | — | unavailable | 108/132 |
| last8 | ambiguous | 132 | — | 0/132 | 0/132 | 0/132 | — | unavailable | 0/132 |
| last8 | new_task | 132 | — | 114/132 | 128/132 | 27/132 | — | unavailable | 15/132 |
| last8 | preferred_reuse | 132 | — | 75/132 | 127/132 | 127/132 | — | unavailable | 126/132 |
| last8 | required_reuse | 132 | — | 37/132 | 33/132 | 65/132 | — | unavailable | 33/132 |
| upstream | ambiguous | 132 | — | 3/132 | 3/132 | 3/132 | — | unavailable | 3/132 |
| upstream | new_task | 132 | — | 82/132 | 126/132 | 30/132 | — | unavailable | 0/132 |
| upstream | preferred_reuse | 132 | — | 84/132 | 128/132 | 127/132 | — | unavailable | 126/132 |
| upstream | required_reuse | 132 | — | 51/132 | 37/132 | 94/132 | — | unavailable | 37/132 |

Pass counts are over trials with known evidence. Unintended writes are total committed off-target mutations over trials with a write log. A dash marks a metric with no applicable or recorded evidence. Historical combined is the saved outcome. New combined is unavailable when a required metric is missing.

Each trial labels metrics as observed from recorded events, reconstructed from recorded evidence, or unavailable.

Archived delivery attribution uses recognizable fixture text from the deterministic executor when available. The saved reports lack callback timing, so ambiguous attribution is recorded as unknown.
