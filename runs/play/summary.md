# 标准 agent loop 跑局汇总

共 2 局，判定的 2 局里成功 2 局（native_sr = 1.0）。

| 任务 | robot | status | 环境成功 | tool turns | env steps | 修复次数 | tokens |
|---|---|---|---|---|---|---|---|
| ECMReach | surrol_ecm | completed | ✅ | 2 | 4 | 1 | 39710 |
| NeedleReach | surrol | completed | ✅ | 2 | 11 | 1 | 49387 |

每局的 `prompt.txt` / `calls.jsonl` / `tool_turns.json` / `result.json` 都在同目录下，可以从头复算。
