# 差距分析：任务盘点与工具缺口

两个问题：**(a) 距离标准 PyRUA-Lean 还差哪些；(b) SurRoL 有多少任务，还差多少工具。**

> 阶段 ⑤ 已把 (a) 收口：10 个任务全部经标准 host 跑通，见下。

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
| 9 | StaticTrack | `EcmEnv` | 3 / `cVc` | ✅ 专家 40/40（3–22 步） |
| 10 | ActiveTrack | `EcmEnv` | 3 / `cVc` | ✅ 专家 10/10 survived（mean 2.1 px） |

**10/10 端到端通过**：最后两个跟踪任务挡住它们的是**观测**——`achieved_goal`
是渲染掩膜的像素质心，没有图像管线既看不到目标也判不了成功。现在补了
`look` / `image` / `cvc` / `track` 四个原语。原先挡住 4 个任务的两道硬门
（`ACTION_SIZE != 5`、`ACTION_MODE != "yaw"`）更早就拆掉了。

### 还差多少工具

现在有**两个 robot 类**，因为 PSM 和 ECM 的能力没有交集：

* `SurrolRobot`（PSM）：`state` / `move_to` / `move_to_both` / `set_gripper` / `home`
  （前四个都带 `arm=`，`state` 还返回 `object_yaw` / `grasp_point` / `place_point`）
* `EcmRobot`（ECM）：`state` / `move_to` / `roll_to` / `roll_by`，跟踪任务再加
  `look` / `image` / `cvc` / `track`（没有夹爪，`state` 返回 `eef_pos` /
  `misorientation` / `roll_deg` / `mode`，跟踪任务还返回 `in_view` /
  `target_ndc` / `image_err_px` / `lost`）

10/10 需要的原语已经齐了：

| 需要什么 | 覆盖任务 | 新增接口 | 难度 |
|---|---|---|---|
| ~~双臂表面~~ | ~~NeedleRegrasp、BiPegTransfer~~ | ~~`move_to(arm=)`、`state(arm=)`~~ | ✅ 已完成 |
| ~~`pitch` 通道~~ | ~~NeedleRegrasp~~ | ~~`move_to(target_pitch=)`~~ | ✅ 已完成 |
| ~~ECM `dmove`~~ | ~~ECMReach~~ | ~~`EcmRobot.move_delta`~~ | ✅ 已完成（`move_to`） |
| ~~ECM `droll`~~ | ~~MisOrient~~ | ~~`EcmRobot.roll`~~ | ✅ 已完成（`roll_to` / `roll_by`） |
| ~~ECM `cVc`~~ | ~~StaticTrack、ActiveTrack~~ | ~~`EcmRobot.track`~~ | ✅ 已完成（比例 + 速度前馈） |
| ~~图像~~ | ~~StaticTrack、ActiveTrack~~ | ~~`look()` + `image(camera)`~~ | ✅ 已完成（掩膜质心缓存，不耗步数） |

---

## (a) 距离标准 PyRUA-Lean

**结论：已对齐（阶段 ⑤ 完成）。** 原先列出的 11 层里，1–9 全部落地，10 是入口
差异不是能力差异，11 由 agent loop 承担。剩下的差别是**能力**（没有 VLA、没有
GPU 侧 env server），不是**接口**。

复用上游 5 个模块：`_backend`、`_robot`、`prompt`、`runner`、`sandbox`。
本仓库自己写的是：`surrol_adapter.py` / `surrol_ecm_adapter.py`（后端与 robot 类）、
`repro/pyrualean_plugin/`（包内注册 + host + 安装器）。

| # | 层 | 标准实现 | 现状 | 说明 |
|---|---|---|---|---|
| 1 | Robot 契约 | `RobotBase` + ledger + `ABSENT_MEMBERS` + `live_success` | ✅ 全部实现 | 两个 robot 都完整 |
| 2 | Prompt | `render_prompt(card, knowledge=..., robot_cls=...)` | ✅ 直接调用 | `knowledge/surrol*.md` 按 robot 选 |
| 3 | Sandbox | `audit_source` / `blocked_names` / `make_builtins` | ✅ 直接调用 | 无改动 |
| 4 | 单发执行 | `runner.run_policy` | ✅ 直接调用 | `play.py` 内部走这条 |
| 5 | Agent 循环 | `armstk.ArmToolkit` + `play.play_episode(max_attempts=3)` | ✅ `boot()` 返回 `(backend, [])`，`make_backend` 交给 `play.py` | 真实 LLM 跑局见下 |
| 6 | Host 模块 | 10 个符号 | ✅ `pyrualean/hosts/surrol_native.py` | `Cell`…`main` 全在，另加 `make_backend` |
| 7 | 包内注册 | `pyrualean/surrol.py` + `ROBOTS` | ✅ `surrol.py` / `surrol_ecm.py` | `install.py` 幂等拷贝，不动上游源码树 |
| 8 | 视觉 / 工件 | `CAMERAS` / `image` / `artifact` | ✅ PSM 无相机、ECM 有 `endoscope` | 提示词按 robot 改写那句话；跟踪任务 `artifact()` 有帧 |
| 9 | 评估 | `evaluation/{metrics,compare}.py` | ✅ `result.json` 是 `pyrualean-episode-v2` | `summarize()` 三个任务 3/3；`compare` 需要 rpent 对手才配对 |
| 10 | CLI | `cli.py` 8 个子命令 | ⚠️ 用 `pyrualean.play` / host 的 `main` | 上游 `cli.py` 只认 libero/robocasa 等 |
| 11 | 重试 | `generate.py::_retries()` | ✅ 由 `play_episode` 的 3 次修复循环承担 | 每次重试都是一轮新 LLM 调用 |

### 验收

```bash
export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src
envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_plugin   # 3/3
envs/surrol-py311/bin/python -m pyrualean.play --robot surrol_ecm --arm cells \
    --task ECMReach --runtime claude --out runs/play_ecm               # environment_success
```

### 还没有的（能力差异，非接口差异）

* **VLA**：`primitives="no-vla"` 是唯一选项；没有策略模型可调。
* **env server / 并行**：PyBullet 一进程一仿真，`boot()` 不返回 daemon，跑局是串行的。
* **`world_map` / `show`**：ECM 有 `show('endoscope')` 与图像返回，PSM 侧没有相机。

见 [roadmap.md](roadmap.md) 第 ⑤ 阶段。
