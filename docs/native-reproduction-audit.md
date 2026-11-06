# Astra 复现协议审计（2026-11-07）

审计基点：本仓库 `8f2b80bb651396b1d855adefc607d33d500ef63c`；固定 SurRoL
`a903fa6de40b41e1cad12ddd2d4a6758ec78e817`、PyRUA-Lean
`20dbb21e823030077ff4ddd4463cb91e36277515`。本文是源码与已存产物审计，
不代表 Astra 已运行成功，也不把环境自检计为模型结果。

## 结论与复现边界

现有接入复用了 PyRUA-Lean 的 agent loop、沙箱、`robo` 契约和结果格式，
可以开展 **PyRUA-Lean 在 SurRoL 上的完整 10 任务扩展复现**。
[PyRUA 原论文 Table 1、§3.1 和 §3.4](https://arxiv.org/html/2610.01939v2)
允许状态和成功信号，主要比较同 planner、原语和任务实例下程序组合及反馈。
RoboDojo 的无特权 RGB 设置是该 benchmark 的具体协议，不能把它设为
SurRoL 机制复现的强制门槛。当前应审计的是 SurRoL 原生公开 observation
与 adapter 额外暴露的内部抓取约束、手调抓放点、专家配方之间的差异。
一次完整 SurRoL 跑量不等于官方 RoboDojo 全 benchmark 复现；完整视觉
版本属于可选增强轨道，不阻塞用户请求的 SurRoL 复现。

建议明确区分三个实验条件，保留完整原始轨迹：

| 条件 | 用途 | 必须固定的差异 |
|---|---|---|
| 历史口径 Astra 对照 | 尽量复核 DeepSeek 84/100 | 旧知识文本、rich/on-motion、40 turns、分任务时间上限；如 runtime 改成 openai，明确其系统提示/工具差异 |
| Astra 原生执行器 + SurRoL 扩展（当前主线） | 使用上游代码和可追溯模型配置，跑满全部任务 | 标注 exact-state + expert-knowledge；披露 adapter 超出原生 obs 的信息 |
| 视觉增强或官方 RoboDojo（可选外部验证） | 扩展到不同观测条件或官方 benchmark | 需要独立环境/观测适配；不是 SurRoL 机制复现的验收前提 |

## 官方设置与当前设置

[官方 RoboDojo 适配说明](https://dagroup-pku.github.io/PyRUA-Lean/docs/robots/robodojo/)
明确使用三路 RGB、两臂自身状态和任务指令，不提供物体位姿、深度或相机矩阵；
任务知识统一且不含任务配方，终局由官方 client 判断。其公开配置是
`openai`、Astra high、100 turns、5400 秒、pure、on-demand；回复上限 8192，nudges 20。
这是 RoboDojo 的配方，不能直接称为 SurRoL 官方配方。

本仓库历史设置及从 `runs/play/*/result.json` 复算的事实：

| 项 | 历史 100 局 |
|---|---|
| 模型 | `deepseek/deepseek-v4.1-flash` |
| runtime | `claude`（Claude Agent SDK） |
| feedback / images | `rich` / `on-motion` |
| `max_turns` / `budget_mode` | 40 / `calls`（时间仍是兜底上限） |
| 时间上限 | 8 任务 600 秒；双臂 1200 秒 |
| reasoning 元数据 | `xhigh`，不能据此推断 provider 实际推理预算 |
| 环境步数 | 9 任务 50 步；ActiveTrack 500 步 |
| nominal seeds | 每任务 0–9 |
| 成功数 | 84/100；双臂 5/20 |
| tokens | 17,022,126（历史 runtime 的计数口径） |
| retained status / attempts | 100 个 `completed`，均 `planner_attempts=1` |

复算命令：`python -m repro.code_as_action.play_stats --json`。
这能复算保留的 100 个结果，不代表此前丢弃/重跑的尝试不存在。

## 10 任务范围、判据与观测

任务清单来自 `repro/surrol_compat.py`、两个 adapter 和 host。

| 任务 | 动作 | 步数上限 | 评判 |
|---|---|---:|---|
| NeedleReach | 单臂 5D，yaw | 50 | 官方 `info.is_success`，锁存成功 |
| NeedlePick | 单臂 5D，yaw | 50 | 同上 |
| GauzeRetrieve | 单臂 5D，yaw | 50 | 同上 |
| PegTransfer | 单臂 5D，yaw | 50 | 同上 |
| NeedleRegrasp | 双臂 10D，pitch | 50 | 同上 |
| BiPegTransfer | 双臂 10D，yaw | 50 | 同上 |
| ECMReach | ECM 3D，dmove | 50 | 官方 `info.is_success`，锁存成功 |
| MisOrient | ECM 1D，droll | 50 | 同上 |
| StaticTrack | ECM 3D，cVc | 50 | 同上 |
| ActiveTrack | ECM 3D，cVc | 500 | 完整存活且目标未丢失；不是官方 success event |

`Cell.budget` 将请求上限限制在原任务上限以内，因此不能为了双臂过关
偷偷增加到 100 步或允许任意重置。新增更长时域只能作为另列的实验条件。
除 ActiveTrack 外，当前后端一旦见到成功就停止后续动作；论文需说明是
“曾达到官方成功条件”，而非模型 finish 后重新独立检查稳定终态。

PSM 的 `state()` 和初始 task card 提供 `object_pos`、`object_yaw`、
`grasp_point`、`place_point`、`achieved_goal`、`desired_goal`、`goal_dist`、
`holding`、`success` 等。`grasp_point/place_point` 还包含逐任务人工偏移和
当前物体 link/末端位置计算，不能描述为只给机器人本体状态。
但 SurRoL 自身 `psm_env.py::_get_obs` 已包含物体/waypoint 位姿和
achieved/desired goal，因此不能把这些字段全部称为超协议特权。
应该逐字段检查是否可从原生 observation 恢复，再单列直接读取内部
constraint 的 `holding` 和经过任务专门调优的抓放点。
PSM 没有 RGB，相机只在 ECM 跟踪两任务实际产生图像。

ECM 跟踪的 `look()` 由 simulator segmentation/object ID 计算质心；
目标出视野后还从世界坐标投影给出方向。这与从 RGB 经学习视觉模型估计
目标的位置不同。内置 `track()` 是比例反馈加速度前馈控制器，允许模型
一个调用完成整段跟踪。它是已存在的强原语，不是新模型自主发现的控制器。

知识文件 `surrol*.md` 包含 oracle 和实测专家的具体任务流程，例如双臂
接近高度、交接顺序、后撤方向、步长和逐任务实测成功率。应在论文中公开
这些知识，并在创新对照里保持一致；需要另设“仅 API/通用知识”消融，
避免把人工策略知识带来的成功归因于 agent 优化。

## 必须先处理的可比较性问题

1. **当前知识不同于历史知识。** 当前 `knowledge/surrol.md` 新增一段
   针对历史 PegTransfer seed 4 的失败修复，要求冻结抓取前 `grasp_point`，
   并修改示例代码注释。历史 100 局的 PSM 提示不含这段。
   对旧 84/100 比较时必须说明这项混杂，或从历史 `prompt.txt` 固定旧知识。
   此处既有 seeds 已参与专家/知识开发；未来 held-out 评测应另固定新种子范围。
2. **ActiveTrack 的 seed 不能当作配对轨迹。** 官方 `ecm_active_track.py`
   构造 `Trajectory(..., seed=None)`，会重新播种全局 NumPy RNG。
   历史 0–9 是运行标签，不保证同 seed 同轨迹。官方随机运行可保留作为主表，
   但同轨迹配对需单独声明 pinning/replay 条件，保存实际轨迹或其校验值。
   本仓库 `track_probe.py` 已给出 `pinned_rng` 分析方法。
3. **超时不能一律当基础设施错误。** 已有文档允许 timeout 重跑一次，
   包括模型在 API 探测上耗尽时间的情况。正式协议应保留第一次尝试作为
   主结果；纯 provider 失败可另列补跑，但不得从分母悄悄删除策略超时。
4. **完整 benchmark 必须按预定 cell 清单计数。** 现有 `_summarise` 排除
   没有 result 的行，`--summary-only` 只扫描已有结果。必须同时报告
   expected/completed/missing/infra_failed/policy_failed，未跑满不能称完整。
5. **resume 需要身份校验。** 现有 `--resume` 只看 `result.json` 存在，
   不核对模型、预算、feedback、prompt/upstream hash，容易复用错结果。
   新批次用独立目录，并冻结 manifest；结果路径不是唯一身份凭据。
6. **模型名不是模型验证。** 上游 openai runtime 的 generation `model`
   来自请求参数，不能单凭字段证明代理实际路由到了 Astra。应记录
   请求模型、返回模型、代理 alias 配置的脱敏摘要和探针结果。

## Astra 接口接入细节

固定的 [上游 `play.py`](https://github.com/DAGroup-PKU/PyRUA-Lean/blob/20dbb21e823030077ff4ddd4463cb91e36277515/src/pyrualean/play.py)
已原生支持 `--runtime openai`、`OPENAI_BASE_URL` / `--base-url` 和
`OPENAI_API_KEY` / `--api-key-env`；不用自己重新实现 agent loop。
必须给 openai runtime 显式传 `--openai-extra-body '{"reasoning_effort":"high"}'`。
单独 `--reasoning high` 不会把该参数写进 chat request。
上游还支持 `--openai-max-tokens`、`--openai-nudges`、`--openai-timeout-s`，
审计基点的 `play_suite.py` 尚未转发这些选项，也不转发 feedback/images；
本轮 runner 更新已显式转发并冻结这些参数，见下。

最小功能探针应覆盖一次纯文字回复、带 `python` tool 的调用与返回、
ECM 图片请求。只验证 `/v1/models` 或一次文字输出不足以证明 benchmark 能跑。
通过代理时应冻结 endpoint/模型/推理强度等脱敏配置，密钥仅从本机环境加载。

## 环境与发布要求

`requirements.txt` 与旧 lock 不足以重建完整 agent 实验：
`repro/surrol_compat.py` 顶层需要 `gymnasium`，runtime 还有 PyRUA-Lean 的
依赖；旧 lock 的 SurRoL editable 路径是开发机绝对路径，不能在本机照装。
安装后应保存实际 Python、pip freeze、两个 upstream commit 和插件校验。
`selftest_plugin` 只覆盖 3 种代表形态，不等价 10 任务全覆盖；模型正式跑前
应做每任务 reset/step/官方 oracle 或已有专家 smoke，并记录失败原因。

发布时提交：固定配置/manifest、每局 result、完整模型输入输出、程序、
calls/环境步数、聚合器与分任务 CI。缺失、错误、重跑都保留；模型输出中的
成功自述不作为判据。历史 HER+DEMO 0/50 已知损失实现错误，不可作为公平
RL 对手；应修复、核对官方公式并重新训练后才能进入方法优劣主表。

## 本轮已修复的执行与统计问题

`play_suite.py` 现已增加：显式 runtime 参数及双臂时间预算；源码/知识/
上游 revision/配置/完整 cell 清单 manifest；固定计划分母和增量完成率；
基础设施错误、超时、策略失败和缺失分列；配置或源码不匹配时拒绝 resume；
终态记录、进程标识与内核互斥锁。缺乏终态记录的局不会被自动重启。
失败尝试保留，不通过重跑挑选结果。历史无 manifest 目录仅支持带“不知
完整计划”标记的只读扫描汇总，不被自动接纳进新实验。

`tests/test_play_suite.py` 的 12 项协议测试在 Windows 和 WSL 均通过，
包括真实子进程落盘、resume 不重复执行、第二进程无法抢锁覆写 manifest。
本轮未改知识卡、仿真器或历史结果；以上审计发现保留了原始代码基点的
事实，修复后的 runner 仍不能消除历史知识变更和观测协议差异。
