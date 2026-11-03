# 标准 agent loop 跑局汇总

共 11 局，判定的 11 局里成功 9 局（native_sr = 0.8182）。

| 任务 | robot | 预算 | status | 环境成功 | tool turns | env steps | tokens |
|---|---|---|---|---|---|---|---|
| NeedleReach | surrol | 600s / 40 turns | completed | ✅ | 2 | 11 | 49387 |
| NeedlePick | surrol | 600s / 40 turns | completed | ✅ | 4 | 29 | 109662 |
| GauzeRetrieve | surrol | 600s / 40 turns | completed | ✅ | 4 | 27 | 97963 |
| PegTransfer | surrol | 600s / 40 turns | completed | ✅ | 4 | 34 | 195776 |
| NeedleRegrasp | surrol | 600s / 40 turns | timeout | ❌ | 4 | 26 | — |
| NeedleRegrasp_b1200 | surrol | 1200s / 40 turns | completed | ✅ | 5 | 21 | 411266 |
| BiPegTransfer | surrol | 600s / 40 turns | completed | ❌ | 7 | 50 | 650614 |
| ECMReach | surrol_ecm | 600s / 40 turns | completed | ✅ | 2 | 4 | 39710 |
| MisOrient | surrol_ecm | 600s / 40 turns | completed | ✅ | 3 | 7 | 54752 |
| StaticTrack | surrol_ecm | 600s / 40 turns | completed | ✅ | 3 | 14 | 55739 |
| ActiveTrack | surrol_ecm | 600s / 40 turns | completed | ✅ | 4 | 500 | 70037 |

每局的 `prompt.txt` / `calls.jsonl` / `tool_turns.json` / `result.json` 都在同目录下，可以从头复算。
