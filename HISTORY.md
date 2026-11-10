# PyRUA-SurRoL

把 [PyRUA-Lean](https://github.com/DAGroup-PKU/PyRUA-Lean) 的 **code-as-action** 范式接到
[SurRoL](https://github.com/med-air/SurRoL) 手术机器人仿真器上：让 LLM 直接写一段
Python 代码，在持久 cell 中组合机器人原语、读取状态和处理反馈，驱动 dVRK PSM 与 ECM。

**2026-11-07 Astra 全任务结果：99/100。** 当前适配器的 10 任务 × 10 seeds 已全部完成并独立审计，
目标任务 89/90、ActiveTrack 存活 10/10，唯一失败为 BiPegTransfer seed 4。无缺失或基础设施错误。
完整[逐任务报告与原始证据](results/astra-20261107/report.md)已保存；新基线协议见
[Astra benchmark](docs/astra-benchmark-20261107.md)；安装步骤见
[本机环境验收](docs/local-setup-20261107.md)，复现边界与后续研究见
[原生流程审计](docs/native-reproduction-audit.md)和[研究路线](docs/research-directions-20261107.md)。
随后完成的[20 局配对 pilot](results/astra-paired-pilot-20261107/report.md)中，cells 和直接工具均为 10/10；
模型回复为 37 对 71，总 tokens 为 440,253 对 853,788。随后独立完成的[200 局配对对照](results/astra-paired-200-20261107/report.md)
中，两侧均 **99/100**；cells/直接工具的模型回复为 **382/708**，总 tokens 为 **4,550,805/8,525,375**。
100 对初态与共享条件全部核验；模型回复少 46.0%、总 tokens 少 46.6%，两侧唯一失败均为 BiPegTransfer seed 4。
[可复算图表与图注](results/astra-paired-200-20261107/figures/README.md)保留全部 100 对，包括 cells 总 tokens 更高的 9 对；输入、输出和总量分别展示，cells 的输出 tokens 总量实际高 10.3%。
这些场景已有开发暴露，不据此宣称未见泛化；tokens 降幅也不等同于已核验的货币节省。
唯一历史失败的[物理诊断](docs/bipeg-seed4-physics-diagnostic-20261107.md)及[第二平台可行性](docs/second-benchmark-feasibility-20261107.md)也已记录。
随后冻结全部 10 个 seed-0 程序：[源场景回放一致性](results/offline-fixed-source0-20261107/report.md)为 10/10；
[另 90 个开发场景](results/offline-fixed-dev1-9-20261107/report.md)为 **88/90**，评测新增模型调用为 0，来源生成成本单列。
这是固定程序开发基线，尚无 RSI 改进结论。三个任务已按[预先提交的计划](docs/code-repair-development-plan-20261107.md)扩展到 seeds 0–39：
[开发 bank 为 114/120](results/offline-headroom-dev10-39-20261107/report.md)，选定的[三个失败重复检查](results/offline-failure-confirmation-20261107/report.md)均重现，初态和规范化原语记录一致。
[程序修复开发协议 v2](docs/repair-development-protocol-v2.md)在前三次生成后发现静态检查器混淆函数局部变量，已[技术中止并完整留证](results/repair-development-v2-20261107/report.md)，
实际新增生成成本 55,530 tokens、新候选环境评测 0 次；两次误拒不算模型或方法失败。
[检查器修复及兼容边界](docs/repair-static-checker-v2-20261107.md)已独立复核，repair 与独立报告器共 191 项测试通过。
[v3 完整开发结果](results/repair-development-v3-20261107/final/README.md)已按[冻结协议](docs/repair-development-protocol-v3.md)完成并通过两套归档核查：
三个任务、每任务 40 个开发场景，B0/B2/B3/B4/C1/A1 分别为 **114/117/118/116/116/119（各 120）**。
A1 修复 PegTransfer 的五个原始失败且无新增退化；B4/C1 各新增一个退化。A1 达到事前规定的扩大开发复核信号，但仅一次搜索重复、并非未见测试或已成立的算法创新。
全部 30 次生成消耗 **507,516 tokens**；完整 1,260 个逻辑条目对应 495 份去重物理证据，其中本轮新增 375 次评估；源成本与停机 v2 另列。[图表及逐场景记录](results/repair-development-v3-20261107/final/figures/README.md)可复算。
过程记录继续保留：[前三槽](results/repair-development-v3-20261107/checkpoint-03/report.md)、[首轮 15 槽](results/repair-development-v3-20261107/checkpoint-15/report.md)、[全部 30 槽搜索](results/repair-development-v3-20261107/checkpoint-30-search/report.md)。
[公开回放诊断](docs/repair-first-regression-audit-20261107.md)发现：seed 5 的原程序在移动未完全到位后仍完成任务，三个重写候选却提前退出；模型看到成功结局，但没有收到这一段中间过程。这是反馈可见性线索，尚无因果修复或方法收益结论。
[新颖性核查](docs/repair-novelty-audit-20261107.md)表明失败反馈、测试多样性与回归 gate 已有直接先例；当前组合仍是待检验的可行性方案，不能据此主张新算法贡献。
[知识消融盘点](docs/surrol-knowledge-ablation-audit-20261107.md)进一步区分任务配方与必要 API 契约：只删知识 Markdown 仍有 API 文档和原语中的专家设计，不能直接称为“无专家”条件。此项尚未执行，不改变 v3。
独立的 [LIBERO-PRO 环境安装](docs/libero-paper-setup-20261107.md)与[双相机渲染/动作检查](docs/libero-environment-smoke-20261107.md)已通过，尚未运行该平台的模型策略。
作者版Codex CLI 0.155.1已隔离安装，[经本地代理的Astra文本/工具真实往返](docs/codex-astra-transport-preflight-20261107.md)通过；
[原生 Codex/MCP 合成验证](docs/native-codex-synthetic-validation-20261107.md)已固定可复核的最终六例：完整响应验证前不释放动作，五种错误响应均为零 MCP/原语调用；这是改变流式时序的受限技术链路，尚非原生机器人 benchmark 结果。
[WSL 到真实 Windows worker 的假 SSE 断连检查](docs/codex-worker-cancel-20261107.md)也已通过，保留首个无效测试及清理记录；其结论仅覆盖客户端断连路径。
[真实原生 Codex/MCP 单局预检](docs/native-codex-surrol-preflight-result-20261107.md)已成功：NeedleReach seed 0，3 次 Responses、1 个 Python cell + finish、9 步后端成功，49,775 tokens，两侧清理完整。这是一局已见开发场景的集成验证，不是完整 Codex benchmark。
[原生提示词来源审计](docs/libero-native-prompt-provenance-20261107.md)记录了尚未恢复的原始 clean guides 等复现边界。
已另存[可重建的 Appendix-E-derived 指南](docs/libero-derived-guides-20261107.md)及零 API/仿真的路由验证；它们不是找回的原论文提示词字节。
原生 [Pi 单服务内存诊断](docs/libero-pi-memory-probe-20261107.md)在 15.24 秒触发 Windows 物理内存保护并清理，尚未就绪；没有 SAM/仿真/API 调用，不能据此声称完整 LIBERO 模型栈已可运行。
下文 84/100 是历史 DeepSeek 结果，不是新的 Astra 分数。

> 状态：**10/10** 任务端到端跑通（单臂 PSM 四个 + 双臂 PSM 两个 + ECM 运动两个
> + ECM 跟踪两个）。每个任务都有"官方 oracle 上限 + 手工专家策略"两条基线，
> 专家策略在全部 10 个任务上达到或超过同 seed 区间的 oracle，双臂、ECM 与跟踪
> 六个任务是明显超过。零样本 LLM 在 10 个任务 × 10 seeds 上做到 **84/100**，
> 其中 8 个任务 79/80、双臂 5/20。见 [docs/roadmap.md](docs/roadmap.md)。

---

## 为什么做这件事

PyRUA-Lean 在 LIBERO / RoboCasa / RoboDojo 等平台研究交互式代码操控：一次模型回复可组合多个机器人原语，
在程序中读取状态、分支、重试和校验，之后仍可继续追加代码与按需观测。程序组合能否节省模型交互，
需要在相同原语、观测和预算下与工具接口配对比较；本仓库明确保留当前适配器的专家知识条件。

SurRoL 正好是这套前提的压力测试场：

- 动作空间是 5 维（xyz 位移 + 工具偏航 + 夹爪），偏航通道在不同臂姿态下**可能整个失效**；
- 抓取是**两阶段**的：夹爪闭合只算"接触"，要抬起来才建立刚性约束；
- 官方 waypoint 在 EEF 坐标系，而运动伺服的是 tip 坐标系，差 `0.0102 * SCALING`。

这些都不是模型能从常识里猜到的，必须实测并写进 knowledge。

---

## 当前状态

| 里程碑 | 状态 | 结果 |
|---|---|---|
| 无 GPU 卡跑通 SurRoL | ✅ | 10 个任务全部可 `reset()`/`step()`，离屏渲染正常 |
| 官方 oracle 上限 | ✅ | **40/40**（NeedleReach 19–20 · NeedlePick 38–43 · GauzeRetrieve 33–35 · PegTransfer 28–43 步） |
| 手工专家策略（4 个原语） | ✅ | **40/40**（7–8 · 30–35 · 33–38 · 34–47 步） |
| 双臂：官方 oracle（seed 0-19） | ✅ | NeedleRegrasp 18/20 · BiPegTransfer 18/20 |
| 双臂：手工专家策略 | ✅ | NeedleRegrasp **59/60** · BiPegTransfer **39/40**（均超过同区间 oracle） |
| ECM：官方 oracle（seed 0-19） | ✅ | ECMReach 20/20 · MisOrient 16/20 |
| ECM：手工专家策略 | ✅ | ECMReach **40/40**（2–12 步）· MisOrient **40/40**（4–20 步） |
| ECM 跟踪：官方 oracle | ✅ | StaticTrack 9/10 · ActiveTrack 10/10 survived（mean 5.61 px） |
| ECM 跟踪：手工专家策略 | ✅ | **StaticTrack 40/40**（3–22 步）· **ActiveTrack 10/10 survived**（mean 2.07 px） |
| ECM 跟踪：同一轨迹配对 | ✅ | oracle 4.90 px vs 专家 **1.60 px**（4 条轨迹，均未跟丢） |
| LLM 单发，修复前基线 | ⚠️ | **22/30**（GauzeRetrieve 4/10）—— `runs/stage1` |
| LLM 单发，修复 yaw 伺服后 | ✅ | **29/30**（10/10 · 9/10 · 10/10）—— `runs/stage1b` |
| 覆盖 SurRoL 全部 10 个任务 | ✅ | **10/10** |
| 标准 PyRUA-Lean 接入（`--robot surrol` / `--robot surrol_ecm`） | ✅ | `selftest_plugin` 3/3；`play.py` 真实 LLM 跑局见下一行 |
| 标准 agent loop：10 个任务 × 10 seeds = 100 局 | ⚠️ | **84/100**（单臂 39/40 · ECM 运动 20/20 · ECM 跟踪 20/20 · **双臂 5/20**）。见 [docs/play-runs.md](docs/play-runs.md) |
| 补测：三个长时序单臂任务的 RL/BC | ⚠️ | SAC+HER 25k 与 **1e5** 步均 **0/50**；BC 100 demos **0/30**（训练 MSE 低，是闭环失效）。同任务 LLM 是 29/30。见 [docs/surrol-baselines.md](docs/surrol-baselines.md) |
| 补测：官方 HER+DEMO 配方 | ❌ | 官方 `herdemo_needlepick.sh` 的语义重实现，SAC/DDPG × 四种变体 × 1e5 步，NeedlePick 与 PegTransfer **全部 0/50**（官方论文同任务 **81.3±1.5%**）。**已定位到根因**：`prm_loss_weight`/`aux_loss_weight` 用反、BC 用 mean 而非 sum、Q 项系数 1.0（官方 0.001）、缺 `action_l2`，导致 actor 到 2 万步时就已经 tanh 饱和、梯度恒为 0、参数精确冻结。旧结果保留但不可用于评价 HER+DEMO。见 [docs/surrol-baselines.md](docs/surrol-baselines.md) |
| 与 SurRoL 其它方法的分层对照 | ✅ | 随机 / SAC+HER / BC / oracle / 专家 / LLM 六层，每个格子带分母。见 [docs/surrol-baselines.md](docs/surrol-baselines.md) |

两次 LLM 运行都完整保留在仓库里，用来对照"改了什么、涨了多少"：

- `runs/stage1`（22/30）：偏航伺服会无界等待一个**在 GauzeRetrieve 的臂姿态下根本转不动**
  的通道，把 50 步预算烧光。修法是给 yaw 加"连续 3 步无改善即放弃"的有界伺服。
- `runs/stage1b`（29/30）：唯一失败是模型笔误 `s.task`（应为 `robo.task`），属 API 层，
  不是物理或规划失败。

Stage 1 的完整报告：[docs/stage1-feasibility.md](docs/stage1-feasibility.md)。
任务盘点与工具缺口：[docs/gap-analysis.md](docs/gap-analysis.md)。

---

## 目录结构

```
├── repro/pyrualean_plugin/    # 装进 PyRUA-Lean 的插件（包内注册 + host + 安装器）
│   ├── surrol.py              #   装成 pyrualean/surrol.py（PSM 的 ADAPTER）
│   ├── surrol_ecm.py          #   装成 pyrualean/surrol_ecm.py（ECM 的 ADAPTER）
│   ├── _surrol_prompt.py      #   按 robot 改写「图像会随动作附上」那句话
│   ├── hosts/surrol_native.py #   10 符号 host：Cell / boot / dump_card / run_episode …
│   └── install.py             #   幂等安装 + --check（不改上游源码树）
├── repro/code_as_action/      # 核心：SurRoL 的 PyRUA-Lean 适配层
│   ├── surrol_adapter.py      #   SurrolBackend + SurrolRobot（state / move_to / set_gripper / home）
│   ├── episode_host.py        #   单 episode 子进程入口
│   ├── generate_stage1.py     #   调模型 → 抽代码 → 沙箱执行
│   ├── selftest_policy.py     #   手工专家策略（单臂四任务的地面真值）
│   ├── surrol_ecm_adapter.py  #   EcmBackend + EcmRobot（state / move_to / roll_to / roll_by）
│   ├── selftest_bimanual.py   #   双臂专家策略（NeedleRegrasp / BiPegTransfer）
│   ├── selftest_ecm.py        #   ECM 专家策略（ECMReach / MisOrient）
│   ├── selftest_track.py      #   ECM 跟踪专家策略（StaticTrack / ActiveTrack）
│   ├── track_probe.py         #   图像管线探针：cVc 增益 / 可复现性 / 与 oracle 配对
│   ├── trace_oracle_bimanual.py  # 双臂 oracle 的 waypoint 与逐步位姿
│   ├── bimanual_probe.py      #   双臂交接机制的探针
│   ├── ecm_probe.py           #   ECM 动作语义与 roll/misorientation 关系的探针
│   ├── selftest_motion.py     #   运动层自检
│   ├── selftest_plugin.py     #   阶段 5 自检：安装 → host → metrics 三种后端形态
│   ├── play_suite.py          #   批量跑标准 agent loop，产物落 runs/play/ 并汇总
│   ├── oracle_ceiling.py      #   官方 get_oracle_action 上限
│   ├── diagnose_peg.py        #   PegTransfer 逐阶段诊断
│   ├── diagnose_bc.py         #   BC 失效模式诊断：逐维拆开 BC 与 oracle 的动作差
│   ├── train_her_demo.py      #   官方 HER+DEMO 配方：演示进 replay buffer + Q-filtered BC
│   ├── peg_search.py          #   PegTransfer 松手点/高度对照实验
│   ├── knowledge/surrol.md    #   写进 prompt 的操作知识（单臂）
│   ├── knowledge/surrol_bimanual.md  # 同上（双臂）
│   ├── knowledge/surrol_ecm.md  #   同上（ECM 内窥镜）
│   └── knowledge/surrol_track.md  #  同上（内窥镜跟踪：质心观测 + cVc）
├── docs/                      # 报告与路线图
├── scripts/                   # 上游拉取
├── runs/
│   ├── stage1/                # 30 个 cell，修复前（22/30）
│   ├── stage1b/               # 30 个 cell，修复后（29/30）
│   └── play/                  # 标准 agent loop：10 个任务 × 10 seeds = 100 局
└── results/                   # Stage 0 的 RL / BC 评估数据
```

每个 cell 目录里是 `prompt_system.txt` / `prompt_user.txt` / `response.txt` /
`policy.py` / `episode.log` / `result.json` —— 可以从头复算每个数字。

第三方运行依赖不入库：`scripts/setup_third_party.sh` 按固定 commit 拉到 `resources/`，
保持与开发时完全一致的目录名（代码里按这个路径装 `sys.path`）。原生预检的 `results/` 证据包另保留少量带原许可证的源码快照，仅用于核对已执行代码，不作为运行依赖。

| 上游 | commit |
|---|---|
| med-air/SurRoL | `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` |
| DAGroup-PKU/PyRUA-Lean | `20dbb21e823030077ff4ddd4463cb91e36277515` |

---

## 快速开始

```bash
# 1. 拉上游（约 50 MB，含 SurRoL 的 URDF/mesh 资产）
bash scripts/setup_third_party.sh

# 2. 建环境（Python 3.11 —— pybullet 3.2.7 只有 cp311 及以下的轮子）
python3.11 -m venv envs/surrol-py311
envs/surrol-py311/bin/pip install -r requirements.txt
```

验证三条基线（都是 CPU，无需 GPU）：

```bash
# 官方 oracle：任务本身是可解的
envs/surrol-py311/bin/python -m repro.code_as_action.oracle_ceiling --seeds 0-9

# 手工专家：现有 4 个原语足够完成任务
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy --seeds 0-9
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_bimanual --seeds 0-19
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_ecm --seeds 0-19
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track --task StaticTrack --seeds 0-39
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track --task ActiveTrack --seeds 0-9

# 图像管线：cVc 增益、ActiveTrack 不可复现、与官方 oracle 跑同一条轨迹
envs/surrol-py311/bin/python -m repro.code_as_action.track_probe --pins 0-3

# 标准 PyRUA-Lean 接入：装插件 → 自检（安装 / host / 评估口径）
export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src
envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_plugin

# LLM 单发：需要模型凭证
ANTHROPIC_AUTH_TOKEN=... ANTHROPIC_BASE_URL=... \
envs/surrol-py311/bin/python -m repro.code_as_action.generate_stage1 \
    --tasks NeedleReach NeedlePick GauzeRetrieve --seeds 0-9

# 标准 agent loop（LLM 在沙箱里写程序、看结果、自己重试；需要模型凭证）
envs/surrol-py311/bin/python -m pyrualean.play --robot surrol --arm cells \
    --task NeedleReach --runtime claude --out runs/play_needle
envs/surrol-py311/bin/python -m pyrualean.play --robot surrol_ecm --arm cells \
    --task ECMReach --runtime claude --out runs/play_ecm
```

模型凭证只从环境变量读（`ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_API_KEY`），仓库里没有任何密钥。

---

## 文档

| 文件 | 内容 |
|---|---|
| [docs/roadmap.md](docs/roadmap.md) | Stage 2 的五个步骤与验收标准 |
| [docs/gap-analysis.md](docs/gap-analysis.md) | 10 个任务的动作接口盘点 + 距离标准 PyRUA-Lean 的差距 |
| [docs/play-runs.md](docs/play-runs.md) | 10 个任务 × 10 seeds（100 局）的标准 loop 跑局、失败模式与统计口径 |
| [docs/surrol-baselines.md](docs/surrol-baselines.md) | 分层对照表：随机 / SAC+HER / BC / 官方 oracle / 手工专家 / LLM，每格带分母 |
| [docs/stage1-feasibility.md](docs/stage1-feasibility.md) | Stage 1 可行性报告 |
| [docs/stage0-surrol-cpu.md](docs/stage0-surrol-cpu.md) | 无 GPU 环境下的 SurRoL 复现（Stage 0） |
| [docs/stage0-summary.md](docs/stage0-summary.md) | Stage 0 完整数据 |

---

## 上游与引用

- SurRoL — Xu et al., *SurRoL: An Open-source Reinforcement Learning Centered and dVRK Compatible
  Platform for Surgical Robot Learning*, IROS 2021. [arXiv:2108.13035](https://arxiv.org/abs/2108.13035)
- PyRUA-Lean — [DAGroup-PKU/PyRUA-Lean](https://github.com/DAGroup-PKU/PyRUA-Lean)

本仓库的运行代码为适配层与实验代码；上游依赖及审计源码快照按各自许可证使用（SurRoL: MIT，PyRUA-Lean: Apache-2.0）。
