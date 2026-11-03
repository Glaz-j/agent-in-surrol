# 标准 agent loop 跑局：10 个任务 × 1 局

这是阶段 ⑤ 的「跑量」证据。接口通不通由 `selftest_plugin` 证明；**这一份要回答的是：
把 10 个任务原样交给真实 LLM，标准流程（沙箱写程序 → 调原语 → 看结果 → 自己修）
能不能跑完、成不成**。

产物全部在 [`runs/play/`](../runs/play/)，每局目录里有 `prompt.txt` / `calls.jsonl` /
`tool_turns.json` / `result.json` / 模型写的 `workspace/cell_*.py`，可以从头复算。

---

## 设置

| 项 | 值 |
|---|---|
| 运行时 | `python -m pyrualean.play --arm cells --runtime claude` |
| 模型 | `deepseek/deepseek-v4.1-flash`（`--model $ANTHROPIC_MODEL`） |
| 预算 | **600 s / 40 tool turns 每局**（重跑见下） |
| 反馈模式 | `--feedback rich`（原语状态 + ledger 一起返回） |
| 图像 | `--images on-motion`（ECM 任务在动作后附当前帧，PSM 无相机） |
| 修复循环 | `play_episode(max_attempts=3)`，默认开启 |
| 种子 | 全部 seed 0 |

**重跑规则**（事先定好，不挑结果）：只有 `status=timeout`——即预算在模型
走到 `finish` 之前就把进程掐了、属于**基础设施截断**而非策略失败——的 cell，
用 1200 s 重跑一次，新旧两局都留在仓库里。走到 `finish` 的失败一律按失败记。

---

## 结果

共 11 局（10 个任务 + 1 次重跑），**9 局环境成功**。

| 任务 | robot | 预算 | status | 成功 | tool turns | env steps | tokens |
|---|---|---|---|---|---|---|---|
| NeedleReach | surrol | 600s | completed | ✅ | 2 | 11 | 49 387 |
| NeedlePick | surrol | 600s | completed | ✅ | 4 | 29 | 109 662 |
| GauzeRetrieve | surrol | 600s | completed | ✅ | 4 | 27 | 97 963 |
| PegTransfer | surrol | 600s | completed | ✅ | 4 | 34 | 195 776 |
| NeedleRegrasp | surrol | 600s | **timeout** | ❌ | 4 | 26 | — |
| NeedleRegrasp（重跑） | surrol | 1200s | completed | ✅ | 5 | 21 | 411 266 |
| BiPegTransfer | surrol | 600s | completed | ❌ | 7 | 50 | 650 614 |
| ECMReach | surrol_ecm | 600s | completed | ✅ | 2 | 4 | 39 710 |
| MisOrient | surrol_ecm | 600s | completed | ✅ | 3 | 7 | 54 752 |
| StaticTrack | surrol_ecm | 600s | completed | ✅ | 3 | 14 | 55 739 |
| ActiveTrack | surrol_ecm | 600s | completed | ✅ | 4 | 500 | 70 037 |

**一次通过 8/10**；NeedleRegrasp 在 1200 s 下通过；**BiPegTransfer 失败**。
合计约 1.73 M tokens。

按原语形态分：

| 组 | 任务数 | 一次通过 | 放宽预算后 |
|---|---|---|---|
| 单臂 PSM | 4 | 4/4 | 4/4 |
| 双臂 PSM | 2 | **0/2** | **1/2** |
| ECM 运动 | 2 | 2/2 | 2/2 |
| ECM 相机闭环 | 2 | 2/2 | 2/2 |

---

## 两个失败

### NeedleRegrasp：预算不够（不是策略问题）

600 s 里只走了 4 个 tool turn、26 个 env step，`finish` 是 `null` —— 模型还在
做第 4 个 cell 时进程被掐了。双臂每个原语本身就要跑十几到几十个物理步，
600 s 对「两个臂各动一次」太紧。同样的任务在 1200 s 下 **5 turns / 21 steps
一次通过**，模型自己的总结是：

> NeedleRegrasp solved in 21/50 steps: psm1 dragged the needle to the midline
> handoff (link1 at y=-0.086), psm2 grasped the free end from above, psm1 released
> with a push…

所以这条记录的价值是**标定预算**：单臂 600 s 够用，双臂要 1200 s。

### BiPegTransfer：真实策略失败（模型自己诊断对了）

跑到 `finish`，`status=failure`，第 50 步预算用完时 `goal_dist=0.329`。
模型的自我诊断：

> psm2's wrist yaw servo stalled 0.43 rad short of the bar's required yaw, so the
> first descent twisted/pushed the bar; a recovery re-grasp succeeded
> (holding=True), but the bar slipped out of the jaws during the handoff carry
> because I transported at 1.0*u/step instead of 0.7*u/step. Arm0 then closed on
> air and the 50-step budget expired with goal_dist=0.329.

`calls.jsonl` 印证了这条叙述：

* `move_to(arm=1, target_angle=…, max_steps=8)` → `reached=false, final_dist=0.016`
  ——yaw 没到位就往下压；
* `move_to(arm=0, xyz=…, max_steps=2)` 要走 0.21 的距离 → `reached=false`——
  给 2 步走 0.21 m 本来就不可能；
* `set_gripper(close=True, arm=0)` → `grasp_constraint=false`——夹空。

这是**策略问题**，不是接口问题：同一个任务的专家策略是 39/40，官方 oracle 是
18/20。模型缺的是双臂协同的时序感（先对准 yaw 再下压、搬运降速），而知识卡片
里已经写了这些，它没照做。

---

## 复现

```bash
export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src
envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install

# 10 个任务各一局（600 s / 40 turns）
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite

# 只跑某几个 / 只重写汇总
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite --tasks ECMReach StaticTrack
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite --summary-only

# 双臂换长预算重跑（不覆盖上一轮）
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite \
    --tasks NeedleRegrasp --budget-s 1200 --tag _b1200
```

`play_suite` 一局一个子进程（PyBullet 的仿真状态和 `os.chdir(workspace)` 都是
进程级的），跑完把 `*_events.jsonl` 压成 `.gz`——SDK 的流式事件是 token 级的，
一局能写 10 MB，压缩后约 1.2 MB。

---

## 结论

* **标准流程在 10 个任务上都能跑起来**：每局都产出了 `result.json`，没有一局
  因为接口、host 或评估链路崩掉。
* **单臂 4/4、ECM 4/4**，与已有的 LLM 单发基线（29/30）方向一致。
* **双臂是短板**：0/2（放宽预算 1/2）。瓶颈不在原语，在模型对双臂时序的把握；
  而知识卡片里已经写了正确做法。
* 与专家策略的差距（10/10 → 9/10）正是 code-as-action 想测的东西，不是接入缺陷。