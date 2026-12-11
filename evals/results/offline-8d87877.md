# Offline agent routing

Base commit `8d87877`, fixture version 1, seed 41827.

Each cell shows mean roster bytes and candidate recall as required / preferred. New and ambiguous cases contribute to byte means. They have no designated recall target. Bytes cover the contents of the roster tags. K=16 is an offline comparison point. Production selects at most eight agents.

| Agents | K | upstream_full | last_k_created | evidence_first | evidence_first_no_evidence |
|---:|---:|---:|---:|---:|---:|
| 2 | 4 | 73.2 B · 6/6 / 6/6 | 73.2 B · 6/6 / 6/6 | 277.7 B · 6/6 / 6/6 | 247.2 B · 6/6 / 6/6 |
| 2 | 8 | 73.2 B · 6/6 / 6/6 | 73.2 B · 6/6 / 6/6 | 277.7 B · 6/6 / 6/6 | 247.2 B · 6/6 / 6/6 |
| 2 | 16 | 73.2 B · 6/6 / 6/6 | 73.2 B · 6/6 / 6/6 | 277.7 B · 6/6 / 6/6 | 247.2 B · 6/6 / 6/6 |
| 10 | 4 | 514.2 B · 9/9 / 9/9 | 213.5 B · 3/9 / 3/9 | 519.9 B · 9/9 / 9/9 | 491.2 B · 9/9 / 9/9 |
| 10 | 8 | 514.2 B · 9/9 / 9/9 | 426.3 B · 6/9 / 6/9 | 999.8 B · 9/9 / 9/9 | 970.6 B · 9/9 / 9/9 |
| 10 | 16 | 514.2 B · 9/9 / 9/9 | 514.2 B · 9/9 / 9/9 | 1,236.7 B · 9/9 / 9/9 | 1,206.2 B · 9/9 / 9/9 |
| 50 | 4 | 2,659.2 B · 9/9 / 9/9 | 216.1 B · 3/9 / 3/9 | 523.6 B · 9/9 / 9/9 | 496.2 B · 9/9 / 9/9 |
| 50 | 8 | 2,659.2 B · 9/9 / 9/9 | 424.8 B · 3/9 / 3/9 | 989.9 B · 9/9 / 9/9 | 960.7 B · 9/9 / 9/9 |
| 50 | 16 | 2,659.2 B · 9/9 / 9/9 | 844.5 B · 3/9 / 3/9 | 1,929.5 B · 9/9 / 9/9 | 1,899.6 B · 9/9 / 9/9 |
| 200 | 4 | 10,491.2 B · 9/9 / 9/9 | 210.1 B · 3/9 / 3/9 | 533.3 B · 9/9 / 9/9 | 506.5 B · 9/9 / 9/9 |
| 200 | 8 | 10,491.2 B · 9/9 / 9/9 | 429.8 B · 3/9 / 3/9 | 1,006.5 B · 9/9 / 9/9 | 979.7 B · 9/9 / 9/9 |
| 200 | 16 | 10,491.2 B · 9/9 / 9/9 | 851.5 B · 3/9 / 3/9 | 1,939.7 B · 9/9 / 9/9 | 1,914.9 B · 9/9 / 9/9 |
| 500 | 4 | 26,424.2 B · 9/9 / 9/9 | 192.1 B · 3/9 / 3/9 | 510.7 B · 9/9 / 9/9 | 481.9 B · 9/9 / 9/9 |
| 500 | 8 | 26,424.2 B · 9/9 / 9/9 | 389.8 B · 3/9 / 3/9 | 963.7 B · 9/9 / 9/9 | 935.1 B · 9/9 / 9/9 |
| 500 | 16 | 26,424.2 B · 9/9 / 9/9 | 810.5 B · 3/9 / 3/9 | 1,871.5 B · 9/9 / 9/9 | 1,849.3 B · 9/9 / 9/9 |
| 2,000 | 4 | 106,198.8 B · 9/9 / 9/9 | 224.4 B · 3/9 / 3/9 | 527.9 B · 9/9 / 9/9 | 501.7 B · 9/9 / 9/9 |
| 2,000 | 8 | 106,198.8 B · 9/9 / 9/9 | 424.6 B · 3/9 / 3/9 | 988.3 B · 9/9 / 9/9 | 960.2 B · 9/9 / 9/9 |
| 2,000 | 16 | 106,198.8 B · 9/9 / 9/9 | 832.2 B · 3/9 / 3/9 | 1,911.6 B · 9/9 / 9/9 | 1,889.3 B · 9/9 / 9/9 |

## Two-agent overhead at K=8

| Selector | Mean extra roster bytes vs. upstream |
|---|---:|
| `last_k_created` | +0.0 B |
| `evidence_first` | +204.5 B |
| `evidence_first_no_evidence` | +174.1 B |

## Evidence-first misses

All required and preferred targets were present across the tested trials.

The JSON contains byte counts and recall for each task type, plus per-case summaries and missed positions.

## Upstream size probes

| Agents | Realistic names | Helper names |
|---:|---:|---:|
| 2 | 116 B | 57 B |
| 10 | 558 B | 281 B |
| 40 | 2,158 B | 1,121 B |
| 500 | 26,455 B | 14,001 B |
| 2,000 | 106,222 B | 57,001 B |
