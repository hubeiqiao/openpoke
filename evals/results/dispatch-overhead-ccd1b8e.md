# Helper creation and dispatch overhead

Run `python scripts/build_report.py` to rebuild `site-local/dispatch.md` from saved results.

## Three-way comparison from `live-provider-5c3b83f.json`

The first four counts are correct routing by task. The last counts required-reuse trials with at least one submitted create event, once per trial.

| Version | Required reuse | Preferred reuse | New task | Ambiguous | Created on required reuse |
|---|---:|---:|---:|---:|---:|
| upstream | 51/132 | 84/132 | 82/132 | 3/132 | 46/132 |
| last8 | 37/132 | 75/132 | 114/132 | 0/132 | 85/132 |
| fix | 132/132 | 132/132 | 107/132 | 127/132 | 0/132 |

## Frozen regression screen from `live-provider-ccd1b8e-stage2-fix44.json`

Across 176 trials, 59 had more than one submitted dispatch. Counting every submission after the first per trial, including callbacks, gives 89 extra dispatches.

Of 160 recorded combined successes, 49 had extra dispatches, 48 had at least one failed scripted execution and 49 had either or both. Combined success can hide repeated work and repeated messages to the user.

Most calls overall was alice_childcare_invoice with 500 helpers, repeat 2. It used 25 model calls, submitted 9 dispatches, showed 9 messages and failed the combined check.

Most calls among combined successes was alice_childcare_invoice with 500 helpers, repeat 1. It used 20 model calls, submitted 8 dispatches, showed 9 messages and passed the combined check.
