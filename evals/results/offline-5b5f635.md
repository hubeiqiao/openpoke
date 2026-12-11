# Offline roster baseline

Source `5b5f635`, fixture version 1, seed 41827.

Each cell shows mean roster bytes and candidate recall. Recall counts target inclusion among required- and preferred-reuse trials. The full-roster baseline ignores K and the byte budget. The newest-agents baseline has a 2,048-byte budget.

| Agents | Full K=4 | Full K=8 | Full K=16 | Newest K=4 | Newest K=8 | Newest K=16 |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 73.2 B / 12/12 | 73.2 B / 12/12 | 73.2 B / 12/12 | 73.2 B / 12/12 | 73.2 B / 12/12 | 73.2 B / 12/12 |
| 10 | 514.2 B / 18/18 | 514.2 B / 18/18 | 514.2 B / 18/18 | 213.5 B / 6/18 | 426.3 B / 12/18 | 514.2 B / 18/18 |
| 50 | 2,659.2 B / 18/18 | 2,659.2 B / 18/18 | 2,659.2 B / 18/18 | 216.1 B / 6/18 | 424.8 B / 6/18 | 844.5 B / 6/18 |
| 200 | 10,491.2 B / 18/18 | 10,491.2 B / 18/18 | 10,491.2 B / 18/18 | 210.1 B / 6/18 | 429.8 B / 6/18 | 851.5 B / 6/18 |
| 500 | 26,424.2 B / 18/18 | 26,424.2 B / 18/18 | 26,424.2 B / 18/18 | 192.1 B / 6/18 | 389.8 B / 6/18 | 810.5 B / 6/18 |
| 2,000 | 106,198.8 B / 18/18 | 106,198.8 B / 18/18 | 106,198.8 B / 18/18 | 224.4 B / 6/18 | 424.6 B / 6/18 | 832.2 B / 6/18 |

## Size probes

The probes use an all-distractor roster for realistic names and the plan's helper series for comparison. Byte counts include the two newlines inside the roster tags.

| Agents | Realistic names | Helper names |
|---:|---:|---:|
| 2 | 116 B | 57 B |
| 10 | 558 B | 281 B |
| 40 | 2,158 B | 1,121 B |
| 500 | 26,455 B | 14,001 B |
| 2,000 | 106,222 B | 57,001 B |
