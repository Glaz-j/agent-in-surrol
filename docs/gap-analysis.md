# 差距分析：任务盘点与工具缺口

两个问题：**(a) 距离标准 PyRUA-Lean 还差哪些；(b) SurRoL 有多少任务，还差多少工具。**

---

## (b) SurRoL 任务盘点

官方 README 写的是 "Ten surgical-related tasks"，`surrol/gym/__init__.py` 里正好
**10 个 `register()`**。全部 10 个都实现了 `get_oracle_action()`，每个任务都有
官方脚本策略可以当上限基线。

| # | 任务 | 基类 | 动作维度 / 模式 | 现状 |
|---|---|---|---|---|
| 1 | NeedleReach | `PsmEnv` | 5 / `yaw` | ✅ LLM 10/10 |
| 2 | NeedlePick | `PsmEnv` | 5 / `yaw` | ✅ LLM 9/10、专家 10/10 |
| 3 | GauzeRetrieve | `PsmEnv` | 5 / `yaw` | ✅ LLM 10/10 |
| 4 | PegTransfer | `PsmEnv` | 5 / `yaw` | ✅ 专家 10/10（34–47 步） |
| 5 | NeedleRegrasp | `PsmsEnv` | **10** / **`pitch`** | ✅ 专家 59/60 |
| 6 | BiPegTransfer | `PsmsEnv` | **10** / `yaw` | ✅ 专家 39/40 |
| 7 | ECMReach | `EcmEnv` | 3 / `dmove` | ✅ 专家 40/40（2–12 步） |
| 8 | MisOrient | `EcmEnv` | 1 / `droll` | ✅ 专家 40/40（4–20 步） |
| 9 | StaticTrack | `EcmEnv` | 3 / `cVc` | ❌ 还需图像 |
| 10 | ActiveTrack | `EcmEnv` | 3 / `cVc` | ❌ 还需图像，且非 GoalEnv |

**8/10 端到端通过，2/10 待做**：StaticTrack、ActiveTrack。挡住它们的不是动作
维度（`cVc` 也是 3 维），而是**观测**——这两个任务的 `achieved_goal` 是渲染
掩膜的像素质心，没有图像管线既看不到目标也判不了成功。原先挡住 4 个任务的
两道硬门（`ACTION_SIZE != 5`、`ACTION_MODE != "yaw"`）已经拆掉。

### 还差多少工具

现在有**两个 robot 类**，因为 PSM 和 ECM 的能力没有交集：

* `SurrolRobot`（PSM）：`state` / `move_to` / `move_to_both` / `set_gripper` / `home`
  （前四个都带 `arm=`，`state` 还返回 `object_yaw` / `grasp_point` / `place_point`）
* `EcmRobot`（ECM）：`state` / `move_to` / `roll_to` / `roll_by`
  （没有夹爪，`state` 返回 `eef_pos` / `misorientation` / `roll_deg` / `mode`）

要覆盖 10/10，还差 **3 个原语（一条图像管线）**：

| 需要什么 | 覆盖任务 | 新增接口 | 难度 |
|---|---|---|---|
| ~~双臂表面~~ | ~~NeedleRegrasp、BiPegTransfer~~ | ~~`move_to(arm=)`、`state(arm=)`~~ | ✅ 已完成 |
| ~~`pitch` 通道~~ | ~~NeedleRegrasp~~ | ~~`move_to(target_pitch=)`~~ | ✅ 已完成 |
| ~~ECM `dmove`~~ | ~~ECMReach~~ | ~~`EcmRobot.move_delta`~~ | ✅ 已完成（`move_to`） |
| ~~ECM `droll`~~ | ~~MisOrient~~ | ~~`EcmRobot.roll`~~ | ✅ 已完成（`roll_to` / `roll_by`） |
| ECM `cVc` | StaticTrack、ActiveTrack | `EcmRobot.track` | 中（源码自注 "hyper-parameters are sensitive"） |
| 图像 | StaticTrack、ActiveTrack | `image(camera)` + `centroid(obj_id)` | **高，硬门槛** |

---

## (a) 距离标准 PyRUA-Lean

**结论：接口语义层已对齐，运行层和宿主层没对齐。**

复用了 5 个模块：`_backend`、`_robot`、`prompt`、`runner`、`sandbox`；
自写了 3 个：`surrol_adapter.py`、`episode_host.py`、`generate_stage1.py`。

| # | 层 | 标准实现 | 现状 | 缺口 |
|---|---|---|---|---|
| 1 | Robot 契约 | `RobotBase` + ledger + `ABSENT_MEMBERS` + `live_success` | ✅ 全部实现 | 无 |
| 2 | Prompt | `render_prompt(card, knowledge=..., robot_cls=...)` | ✅ 直接调用 | 无 |
| 3 | Sandbox | `audit_source` / `blocked_names` / `make_builtins` | ✅ 直接调用 | 无 |
| 4 | 单发执行 | `runner.run_policy` | ✅ 直接调用 | 无 |
| 5 | **Agent 循环** | `arms.ArmToolkit` + `play.play_episode(max_attempts=3)` | ❌ 只有单发 | **最大的一块** |
| 6 | **Host 模块** | 10 个符号（`Cell` / `boot` / `dump_card` / `main` …） | ❌ 只有 `run_one` + `main` | 缺 8 个 |
| 7 | **包内注册** | `pyrualean/surrol.py` + `ROBOTS` 加一项 | ❌ 全在包外 | `host=""` 会让 `host_module()` 直接炸 |
| 8 | **视觉/工件** | `CAMERAS` / `image` / `world_map` / `show` / `artifact` | ❌ 4 个方法全 raise | 整个感知层缺失 |
| 9 | **评估** | `evaluation/{metrics,compare,rpent}.py` | ❌ 手写汇总 | 数字不是标准口径 |
| 10 | **CLI** | `cli.py` 8 个子命令 | ❌ 两个脚本 | 只能用这套入口 |
| 11 | **重试** | `generate.py::_retries()`（默认 10 次） | ❌ 无重试 | 模型笔误会直接变成失败 |

### 三个具体后果

1. `python -m pyrualean.play --robot surrol` **跑不起来** —— 所以现在的 29/30
   **不能和 LIBERO / RoboCasa / RoboDojo 上的数字放在同一张表里**，只能内部比较。
2. `primitives="no-vla"` 是空操作 —— 本来就没有 VLA 和视觉，两套 primitive 完全等价。
3. `services` / `guides_subdir` / `show_examples` 全是默认值，prompt 里对应段落不出现。

### 要补多少

| 目标 | 工作量 |
|---|---|
| 变成一等公民（包内注册 + host） | 约 300 行 / 0.5 天 |
| 跑标准 agent loop（含 `finish` 与 3 次修复） | 0.5–1 天 |
| 补齐评估口径 | 约 100 行 / 0.5 天 |

见 [roadmap.md](roadmap.md) 第 ⑤ 阶段。