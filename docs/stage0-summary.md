# 复现报告：SurRoL 无 GPU 环境可行性验证

## 一、论文与资源信息

| 字段 | 内容 |
|------|------|
| 论文标题 | SurRoL: An Open-source Reinforcement Learning Centered and dVRK Compatible Platform for Surgical Robot Learning |
| 作者 | Jiaqi Xu, Bin Li, Bo Lu, Yun-Hui Liu, Qi Dou, Pheng-Ann Heng |
| 会议 | IEEE/RSJ IROS 2021（另有 RA-L'23、ICRA'23 后续工作） |
| arXiv | [2108.13035](https://arxiv.org/abs/2108.13035) |
| 官方代码 | https://github.com/med-air/SurRoL（main 分支，2023-06-28 快照） |
| 官方数据 | 无需外部数据集；URDF/mesh 资产随仓库提供（约 15 MB） |
| 官方权重 | 无（论文训练曲线对应的 checkpoint 未发布） |

### 已使用的官方资源

| 资源 | 来源 | 使用方式 |
|------|------|----------|
| 仿真环境与 10 个任务 | GitHub 官方仓库 | ✅ 直接使用，源码零改动 |
| 机器人 URDF / 场景资产 | 官方仓库 `surrol/assets` | ✅ 直接使用 |
| 脚本专家策略 `get_oracle_action` | 官方仓库 | ✅ 用于验证环境正确性 |
| 官方训练脚本 `run/*.sh` | 官方仓库 | ⚠️ 依赖 baselines + TF1.14，本次未运行 |

### 与官方代码的差异

**没有修改任何官方源码。** 所有适配集中在 `repro/run_headless_demo.py` 的运行时 monkey-patch 中，便于后续对照与回滚。

---

## 二、验证目标

用户要求：**先不申请 GPU 卡，验证 SurRoL 能否在当前环境跑起来。**

因此本次验证的范围是"平台可运行性"，即：

1. 依赖能否装好；
2. 10 个任务能否正确构建物理场景；
3. 机器人运动学 / IK / 物理步进是否正常；
4. 官方脚本专家能否按预期完成任务（说明观测、动作、奖励、成功判定链路正确）；
5. 离屏渲染是否可用（SurRoL 的部分任务依赖相机图像）；
6. CPU 下的吞吐是否足以支撑后续实验。

论文中的强化学习训练曲线不在本次范围内。

---

## 三、环境

| 组件 | 配置 |
|------|------|
| 操作系统 | Debian GNU/Linux 13 (trixie)，内核 5.10.134 |
| CPU | 4 核 |
| 内存 | 7.8 GB |
| GPU | **无**（`nvidia-smi` 不存在） |
| 显示器 | **无**（`DISPLAY` 为空，无 X11） |
| 系统 Python | 3.12.16（pybullet 无 cp312 轮子） |
| 实际运行 Python | 3.11.18（由 `uv python install` 提供的独立 CPython） |
| PyBullet | 3.2.7（官方 cp311 manylinux 轮子） |
| Gym | 0.26.2 |
| NumPy | 1.26.4 |
| 渲染后端 | PyBullet `DIRECT` 模式 + 内置软件光栅化（无 EGL） |

---

## 四、遇到的阻塞与处理

官方 README 的推荐环境是 Ubuntu + Python 3.7 + Gym 0.15.6 + 显示器。直接在新环境运行会遇到以下 4 个硬阻塞：

### 4.1 EGL 插件导致进程直接退出（最关键）

`surrol/gym/surrol_env.py` 第 45–48 行在非 `human` 模式下会**无条件**执行：

```python
egl = pkgutil.get_loader('eglRenderer')
plugin = p.loadPlugin(egl.get_filename(), "_eglRendererPlugin")
```

本机没有 EGL/GPU 时，`loadPlugin` 在 C++ 层打印 `failed to EGL with glad.` 后**直接终止进程**，Python 的 `try/except` 无法捕获。

处理：在 `import surrol` 之前检测 `libEGL`，若不存在则将 `p.loadPlugin` 替换为返回 `-1` 的空实现。PyBullet 的 `DIRECT` 模式本身不需要该插件即可完成物理仿真；相机渲染会自动回退到内置软件渲染器。

### 4.2 Gym API 版本差异

官方代码是旧版 Gym 4 元组 API（`obs, reward, done, info`）。gym 0.26 的 `gym.make()` 会用 `TimeLimit` / `PassiveEnvChecker` 包装环境，按 5 元组解包，导致 `ValueError`。

处理：直接实例化任务类（如 `NeedlePick(render_mode=None)`），绕开 wrapper。环境注册表仍可正常导入。

### 4.3 NumPy 2.x 删除的 API

- `np.float`：ECM 任务中 3 处使用 →
- `ndarray.ptp()`：`surrol/utils/utils.py` 中 `Trajectory` 使用 →

处理：固定 `numpy==1.26.4`，并在兼容层补 `np.float = float`。

### 4.4 roboticstoolbox 与 spatialgeometry 版本冲突

`roboticstoolbox-python 1.1.1` + `spatialgeometry 1.4.2` 会在创建 DH 连杆时抛
`SceneNode.__init__() got multiple values for keyword argument 'scene_children'`。

处理：升级到配套的 `roboticstoolbox-python 1.5.0`。SurRoL 只用到 `RevoluteMDH`、`PrismaticMDH`、`DHRobot.jacob0`、`DHRobot.fkine`，新版 API 完全兼容。---

## 五、验证结果

### 5.1 全部 10 个任务（官方专家策略，60 步）

命令：

```bash
bash scripts/run_all.sh 60
```

| 任务 | 创建耗时 (s) | 单步耗时 (ms) | 吞吐 (steps/s) | 首次成功步 | 观测维度 | 状态 |
|------|:-:|:-:|:-:|:-:|:-:|:-:|
| NeedleReach | 0.169 | 13.03 | 76.8 | 18 | 13 | ✅ |
| GauzeRetrieve | 0.101 | 5.73 | 174.6 | 33 | 25 | ✅ |
| NeedlePick | 0.104 | 10.55 | 94.8 | 38 | 25 | ✅ |
| PegTransfer | 0.123 | 19.67 | 50.8 | 33 | 25 | ✅ |
| NeedleRegrasp（双臂） | 0.226 | 11.96 | 83.6 | 39 | 41 | ✅ |
| BiPegTransfer（双臂） | 0.135 | 44.34 | 22.6 | 43 | 41 | ✅ |
| ECMReach | 0.060 | 1.30 | 768.1 | 17 | 12 | ✅ |
| MisOrient | 0.087 | 0.75 | 1341.1 | 7 | 11 | ✅ |
| StaticTrack | 0.098 | 45.29 | 22.1 | 20 | 16 | ✅ |
| ActiveTrack | 0.096 | 43.79 | 22.8 | 300 步内未成功 | 10 | ⚠️ |

**10/10 任务可创建并稳定步进，9/10 用官方 oracle 在 60 步内达成成功。**

ActiveTrack 是"相机主动跟踪移动目标"的连续控制任务，官方设定 `max_episode_steps=500`。单独跑 300 步后奖励稳定在 0.97（均值 0.957），目标始终在视野内，只是未满足严格的成功阈值。这属于任务本身的难度，不是环境故障。

### 5.2 稳定性与性能基准

- NeedlePick 随机策略连续 500 步：**4.29 s，8.58 ms/步，116.6 步/秒**
- 峰值内存：**252 MB**
- 观测全部为有限值（无 NaN/Inf）
- 官方内置 `env.test(horizon=45)` 流程可直接运行（打印每步动作、achieved goal、desired goal）

### 5.3 离屏渲染

在 `p.DIRECT` + 无 EGL 的条件下，`env.render(mode='rgb_array')` 正常输出 640×480 RGB 图像：

- `results/frames/needle_pick.png`：PSM 机械臂、缝合针、托盘清晰可见（像素 std 33.7）
- `results/frames/ecm_reach.png`：ECM 内窥镜视角，棋盘地面与器械可见（像素 std 48.9）

这意味着依赖视觉观测的任务（如 StaticTrack / ActiveTrack 内部每步调用 `render_image()` + `get_centroid`）也能在当前环境运行。

### 5.4 与论文报告结果的对比

本节原本只覆盖平台可运行性；5.5 节补充了 SAC+HER 训练结果后，已有**一个任务**（NeedleReach）可以与论文的成功率量级对照。已对齐的部分：

| 项目 | 论文/官方实现 | 本次复现 | 状态 |
|------|--------------|----------|:----:|
| 10 个手术任务 | 官方注册 10 个 | 10 个全部可运行 | ✅ |
| 动作空间维度 | PSM 5 维 / ECM 3 维（双臂 10 维） | 一致 | ✅ |
| 观测结构 | GoalEnv dict（PSM）/ ndarray（ECM） | 一致 | ✅ |
| 成功判定 | `_is_success` 阈值 | oracle 可触发 | ✅ |
| 机器人模型 | dVRK PSM / ECM URDF | 原样加载 | ✅ |
| 奖励结构 | 二值稀疏（`is_success - 1`） | 一致 | ✅ |
| 训练预算 | `run/*.sh` 中 `--num_timesteps=1e5` | NeedleReach 25k 收敛；ECMReach 跑到 52.8k | ⚠️ |
| 训练成功率 | 论文报告 HER/SAC 在简单任务上可收敛 | NeedleReach 25k 步 90% | ✅（量级一致，未逐项核对原表） |

---

### 5.5 CPU 小规模 RL 验证（SAC + HER）

**目的**：官方训练栈（`openai/baselines` + TensorFlow 1.14）无法在新环境运行（见第六节），
因此用 PyTorch 侧的 Stable-Baselines3 重写等价训练流程，回答一个具体问题：
**不申请 GPU 卡，能不能在 SurRoL 上把 SAC+HER 训练到收敛？**

**结论先说**：**能，但要挑任务。** NeedleReach 在 25k 步、22 分钟内达到 **90% 成功率**；
ECMReach 则是另一个极端——25k 步 10%，把预算加到 5 万步也只有 8–16%，一直在平台期，
在 4 核 CPU 的合理预算内看不到收敛迹象。

**训练设置**（`repro/train_sac_her.py`）：

| 项目 | 取值 |
|------|------|
| 算法 | SAC + HER（`future` 策略，`n_sampled_goal=8`） |
| 实现 | Stable-Baselines3 2.4.0 + PyTorch 2.5.1（CPU） |
| 网络 | `MultiInputPolicy`，`net_arch=[256, 256]`（策略输入 = observation + achieved_goal + desired_goal） |
| batch / buffer | 256 / 1e5 |
| lr / gamma / tau | 1e-3 / 0.95 / 0.05 |
| `ent_coef` | **固定 0.1**（`auto` 会熵坍塌，见下） |
| `learning_starts` | 5000 |
| 并行环境 | 1（SurRoL 的 pybullet 调用不带 `physicsClientId`，同进程多环境会互相干扰） |
| 评估 | 50 个 episode，确定性策略，成功 = 回合内出现过 `is_success` |

**结果**（随机基线均为 0/50）：

| 任务 | SAC+HER 成功率 | 训练步数 | 训练吞吐 | 训练耗时 |
|------|:--------------:|:--------:|:--------:|:--------:|
| NeedleReach | **90%（45/50）** | 25k | 19.1 steps/s | 21.8 min |
| ECMReach | 10%（5/50） | 25k | 7.9 steps/s | 53 min |
| ECMReach | 8%（4/50） | 50k checkpoint（训练到 52.8k 后停止，约为官方预算的一半） | 18.5 steps/s | 48.9 min |

> 注：ECMReach 25k 的吞吐/耗时是在与行为克隆实验并发运行时测得的（互相争抢 4 个核）；
> 单独运行时约 18.5 steps/s。
> 官方 `run/her_ecmreach.sh` 的预算是 `--num_timesteps=1e5`；本次训练到 52.8k 步时
> 曲线已在 8–16% 平台化，判定无收敛迹象后手动停止，成功率取自 50k 的 checkpoint。

**学习曲线**（每个 checkpoint 评估 50 个 episode）：

NeedleReach（25k 预算）：

| 训练步数 | 5k | 10k | 15k | 20k | 25k（checkpoint） | 25k（最终模型） |
|----------|:--:|:---:|:---:|:---:|:-----------------:|:---------------:|
| 成功率 | 0% | 0% | 0% | 66% | 58% | **90%** |

ECMReach（1e5 预算，实际跑到 52.8k）：

| 训练步数 | 10k | 20k | 30k | 40k | 50k |
|----------|:---:|:---:|:---:|:---:|:---:|
| 成功率 | 0% | 0% | 8% | 16% | 8% |

**两个任务是两种完全不同的形态**：

- NeedleReach 是稀疏奖励 + HER 的典型成功曲线：前 15k 步全零（一次都没成功、没有任何学习信号），
  一旦 replay buffer 里出现成功轨迹，HER 把它重放成大量正样本，成功率在 15k→20k 之间
  从 0 直接跳到 66%，随后稳定在 60–90%；
- ECMReach 则一直起不来：50k 步仍在 8–16% 来回波动，既没有起飞也没有归零。
  它与 NeedleReach 的关键差别是**动作空间更"钝"**：相机臂只有 3 个自由度
  （`ACTION_MODE='dmove'`，位置增量 + 每步 IK），而 NeedleReach 的 PSM 是 5 维且
  直接给末端位姿增量。同样多的样本下，ECM 能覆盖到的有效运动更少。

**一个容易被误读的细节：策略是"压线成功"**

NeedleReach 最终模型的 `mean_return = -47.44`，而每步奖励是 -1、成功得 0，
说明平均在第 **47 步左右**才第一次成功（回合上限 50 步）。
行为克隆的结果也一样（`mean_return = -48.07`）。
两者都说明：学到的策略动作偏保守、移动偏慢，成功率对回合长度和权重微扰都很敏感——
印证是：25k 的 checkpoint 与最终模型的权重最大差异只有 1.3e-3，成功率却从 58% 跳到 90%。
**因此报告成功率时必须同时写明回合长度**，否则数字不可比。

**踩过的坑 1：SAC 的熵坍塌**

第一版直接沿用 SB3 默认的 `ent_coef="auto"`，熵系数在几百步内从 1.0 掉到 0.017，
策略退化为近似确定性动作、几乎不探索，25k 步全程 0 成功
（日志存档 `logs/sac_her_ecmreach_entauto_failed.log`）。
改为固定 `ent_coef=0.1` 并把 `learning_starts` 提到 5000 之后，才有上面那条曲线。
**这是稀疏奖励任务上用 SAC 最容易踩的坑。**

**踩过的坑 2：包装层的观测维度错误**

最早一版 `SurRoLGymEnv` 给 PSM 任务的观测空间是 6 维，而官方
`PsmEnv._get_robot_state()` 返回的是 7 维（位置 3 + 欧拉角 3 + 夹爪 1）。
用错误维度训练出来的 checkpoint 无法在新版代码下加载（obs 6 != 7）。
已修正为直接取 `_get_obs()` 的真实形状；旧 checkpoint 已作废并重跑。
（作废的旧文件已移到 `results/rl/checkpoints/_stale_obs6/`，当前有效的是
`results/rl/checkpoints/<Task>/` 与 `results/rl/checkpoints/ECMReach_1e5/`。）

**踩过的坑 3：HER 模型加载必须传 env**

`HerReplayBuffer` 在 `_setup_model()` 里断言 `env is not None`，
所以 `SAC.load(path)` 会直接抛 `AssertionError`，必须 `SAC.load(path, env=...)`。
且加载用的环境要立即关闭，否则同一进程里会有两个 pybullet client 抢默认 `cid=0`。

**正对照：同一环境上用官方 oracle 做行为克隆**

为排除"环境包装、观测拼接或动作映射写错了"这一可能，用 SurRoL 自带的脚本专家
`get_oracle_action()` 采集示范，训练同规模 MLP 做行为克隆（`repro/bc_oracle.py`）：

| 任务 | oracle 成功率 | 示范数 / 样本数 | BC 成功率 | 策略输入 / 动作维度 |
|------|:-------------:|:---------------:|:---------:|:-------------------:|
| NeedleReach | 100% | 100 条 / 1977 | **100%**（30/30） | 7+3 / 5 |
| ECMReach | 99% | 100 条 / 2908 | **33%**（10/30） | 6+3 / 3 |

BC 只训练约 2 分钟。这说明观测、动作、成功判定这条链路完整可学；
ECMReach 的 BC 只有 33%，也侧面说明这个任务本身更难（相机臂 3 自由度、动作幅度受限）。

> **后续补充（不在 Stage 0 范围内）**：同样的 BC（100 demos、同一网络）在三个
> 长时序单臂任务上是 **0/30**，而训练 MSE 只有 0.006–0.022 —— 拟合没问题，
> 是闭环失效。逐维诊断显示 NeedlePick 死在 yaw 通道（稀疏双峰被 MSE 平均），
> GauzeRetrieve / PegTransfer 是误差累积。见
> [surrol-baselines.md](surrol-baselines.md) 的「三·一」。
> 所以上表的 100% **只在 7 步的 NeedleReach 上成立，不能外推到长时序任务**；
> 它在这里的作用仍然只是验证链路，不是「BC 可用」的证据。

**对"CPU 上做 RL"的判断**：

- **流程层面**：完全可行。训练、checkpoint、加载、评估全链路在 CPU 上跑通；
- **收敛层面**：简单任务（NeedleReach）22 分钟即可到 90%；
  困难任务（ECMReach）跑到官方预算的一半（52.8k 步、49 分钟）仍只有 8–16%，
  在 CPU 上继续加步数的性价比很低；
- **性价比**：若只需要"一个能用的策略"，行为克隆官方 oracle 是 2 分钟 vs 数小时的最优解；
  若目标是研究 RL 算法本身，CPU 可以支撑 NeedleReach 这类任务的完整实验循环。

---

## 六、未覆盖内容与限制

1. **原始训练脚本未运行。** `run/*.sh` 依赖 `openai/baselines` + `tensorflow-gpu==1.14`，后者仅提供 Python ≤ 3.7 的轮子且面向 CUDA 10。当前环境（Python 3.11、无 GPU）无法直接运行。这是训练栈的限制，不是 SurRoL 仿真层的问题。
2. **论文训练曲线只复现了一部分。** 用 SB3 的 SAC+HER 复现了 NeedleReach
   （25k 步 → 90%，见 5.5 节），ECMReach 在 25k 步 10%、52.8k 步仍只有 8–16%；
   DDPG、示范引导 RL、视觉策略均未做，因此不能声称完整复现论文的算法对比表。
3. **Gym 版本差异。** 官方使用 0.15.6，本次使用 0.26.2；对"直接实例化任务类"的用法无影响，但如果后续接入第三方 RL 库，需要额外适配。
4. **视觉策略未验证。** 渲染可用，但没有训练基于图像的策略。
5. **ActiveTrack 未在 300 步内成功**（奖励 0.97），需要训练或更长时间。
6. **成功率对回合长度敏感。** 训练出的策略普遍"压线成功"（第 45–50 步才达成），
   报告数字必须连同回合长度一起看，与论文表格对比时需确认评测设置一致。

---

## 七、复现难度评估

| 维度 | 评分 (1–5) | 说明 |
|------|:----------:|------|
| 论文清晰度 | 4/5 | 平台架构、任务定义、观测/动作空间描述完整 |
| 代码可得性 | 5/5 | 官方仓库完整开源，含全部资产 |
| 数据可得性 | 5/5 | 无需外部数据集 |
| 计算需求（仿真） | 5/5 | 纯 CPU 可跑，单步 < 50 ms |
| 计算需求（训练） | 3/5 | 原始 TF1.14 + baselines 在新环境不可用，需用 SB3 重写；重写后简单任务 CPU 22 分钟可收敛 |
| 整体可复现性 | 4/5 | 仿真层完全可复现；训练层需重写，简单任务已可在 CPU 上复现 |

---

## 八、结论与下一步建议

**结论：可以。在不申请 GPU 卡的情况下，SurRoL 已经可以在当前环境完整跑起来，并且能在简单任务上训练到收敛。**

- 仿真层：10 个任务、运动学、物理交互、成功判定、离屏渲染全部验证通过；
- 训练层：用 SB3 重写的 SAC+HER 在 **NeedleReach 上 22 分钟达到 90% 成功率**（随机基线 0%）；
  ECMReach 即使跑到官方预算一半（52.8k 步）也只有 8–16%，说明"CPU 上能训练收敛"这条结论
  **对有位置增量控制的任务成立，对相机臂这类低自由度任务不成立**。

下一步有三条路线，按成本从低到高：

### 路线 A：CPU 上做小规模 RL 复现（不需要 GPU 卡）

**已完成。** `repro/train_sac_her.py` + `scripts/train_rl.sh` 用 SB3 的 SAC+HER 跑通了
NeedleReach（25k 步 → 90%，22 分钟）与 ECMReach（25k 步 → 10%）。
若要多任务批量验证，按 ~20 steps/s 估算，每个 25k 步任务约 20–55 分钟。

### 路线 B：申请 GPU 卡，复现论文主实验

在 GPU 环境搭建 Python 3.7 + TF1.14 + baselines，或改用 PyTorch 版算法，跑论文的 HER / SAC / DDPG 与示范引导实验，对齐成功率曲线。这是真正意义上的"论文复现"。

### 路线 C：只做 benchmark / 环境评测

不训练，直接产出 10 个任务的观测空间、动作空间、奖励函数、成功阈值、随机策略基线等评测数据，用于后续研究或论文对比。

---

## 九、如何复现本次结果

```bash
# 1) Python 3.11
uv python install 3.11
uv venv --python 3.11 envs/surrol-py311

# 2) 依赖
envs/surrol-py311/bin/pip install -r requirements.txt

# 3) 安装 SurRoL
cd resources/official_code/SurRoL
../../envs/surrol-py311/bin/pip install -e . --no-deps
cd -

# 4) 一键验证全部任务
bash scripts/run_all.sh 60

# 5) 单任务 + 渲染
envs/surrol-py311/bin/python repro/run_headless_demo.py \
    --task NeedlePick --oracle --steps 100 \
    --render results/frames/needle_pick.png

# 6) 训练 SAC + HER（NeedleReach，约 22 分钟/25k 步）
bash scripts/train_rl.sh NeedleReach 25000 50

# 7) 导出学习曲线（每 5k 步的 checkpoint 各评估 50 个 episode）
envs/surrol-py311/bin/python repro/eval_sweep.py --task NeedleReach \
    --glob "results/rl/checkpoints/NeedleReach/step_*.zip" --episodes 50

# 8) 用官方 oracle 示范做行为克隆（约 2 分钟）
envs/surrol-py311/bin/python repro/bc_oracle.py --task NeedleReach --demos 100
```

产物：

- `results/all_tasks.json`：10 个任务的完整指标
- `results/active_track.json`：ActiveTrack 300 步结果
- `results/frames/*.png`：离屏渲染帧
- `results/rl/eval_<Task>.json`：SAC+HER 的随机基线与最终评估
- `results/rl/sweep_<Task>.json`：checkpoint 学习曲线
- `results/rl/sac_her_<Task>.zip`：训练好的策略
- `results/bc/bc_<Task>.json`：行为克隆结果
- `logs/`：各次运行日志
- `experiment.log`：实验总日志