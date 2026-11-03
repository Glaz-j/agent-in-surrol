# SurRoL 上的分层对照表

把本仓库所有跑过的「方法 × 任务」成功率放在一张表里，**每个格子都带分母**。

这张表存在的理由很实在：单局成败没有意义。`10/10` 和 `45/50` 看起来都像
「很高」，但前者换成 50 局可能是 42–50，后者换成 10 局可能是 7–10。不同方法
的训练量、回合长度、seed 区间又各不相同，所以每个数字后面必须同时跟着
**分母**和**口径**，否则不可比。

> 结论先行：本仓库的 LLM（零样本、code-as-action）在 10 个任务上已经跑满
> 10 seeds/任务，成绩见 [play-runs.md](play-runs.md)。RL 与 BC 覆盖了 **5 个
> 任务**（NeedleReach、ECMReach 与三个长时序单臂任务），**双臂那 4 个格子
> 仍然空着** —— 空着就说空着，不拿 LLM 的数字去填。
>
> 更要紧的是：覆盖到的 5 个里，**只有 NeedleReach 与 ECMReach 是真正的强对比**
> （一边接近满分、另一边很低）。另外三个任务是「RL 一边 0、LLM 一边满分」，
> 中间隔着算力这一层，见「三·二」。

---

## 一、口径约定

读表前先看这五条，它们决定了哪些格子能横着比。

| 项 | 约定 |
|---|---|
| **分母** | 每个格子写成 `成功/总局数`。没有分母的数字一律不写进表 |
| **回合长度** | 一律 **50 步**（`PsmEnv` 默认）。ECM 跟踪任务例外：`ActiveTrack` 是 500 步、`StaticTrack` 50 步 |
| **seed 区间** | oracle 与专家策略用 **0–9**（单臂四任务、ECM 四任务）；双臂 oracle/专家用 **0–19** 与 **0–59/0–39**，表里注明 |
| **可复现性** | `ActiveTrack` 的轨迹用 `np.random.seed(None)` 重种，**同 seed 不可复现**。它的数字只能按「重复次数」读，不能按 seed 配对 |
| **"成功"的定义** | 除 `ActiveTrack` 用「是否跟丢」外，其余都是环境自带的 `is_success` |

`ActiveTrack` 还有一个细节：官方 oracle 与专家策略的成功数值是**各自独立**的
重复，不是同一批轨迹。要严格配对得看
[track_probe.py](../repro/code_as_action/track_probe.py) 的 pinned 轨迹结果
（oracle 4.90 px vs 专家 1.60 px，4 条轨迹均未跟丢）。

---

## 二、方法分层

按「用了多少外部信息」从下往上排。越往下，先验越少、越接近本工作想测的东西。

| # | 方法 | 训练/监督量 | 先验来源 | 在本仓库的落地 |
|---|---|---|---|---|
| 1 | 随机策略 | 0 | — | `results/rl/*.json` 里的 `random` 字段 |
| 2 | SAC + HER | 25k–50k env steps | 环境交互 + 稀疏奖励 | `repro/train_sac_her.py`，见 [stage0-summary](stage0-summary.md) |
| 3 | BC | 100 条 oracle 示范 | 专家示范（监督） | `repro/bc_oracle.py` |
| 4 | 官方脚本 oracle | 0 | SurRoL 自带 `get_oracle_action()`（白盒 waypoint） | `repro/code_as_action/oracle_ceiling.py` |
| 5 | 手工专家策略 | 0（人工调参） | 我们自己的 4 个原语 + 知识卡片 | `selftest_policy.py` / `selftest_bimanual.py` / `selftest_ecm.py` / `selftest_track.py` |
| 6 | **LLM code-as-action** | **0（零样本）** | 知识卡片（自然语言）+ 运行时反馈 | `play_suite.py` → `runs/play/` |

两点必须说清楚：

* **#4 和 #5 不是「方法」，是上界参照。** 前者是任务作者的白盒脚本，后者是我们
  读了源码之后手写的。它们的作用是证明「环境可解、原语够用」，不能拿来和
  RL/BC 比样本效率。
* **#2 复现了官方三支里的两支**：`her_ecmreach.sh` 的纯 HER，以及
  `herdemo_needlepick.sh` 的 **HER + 示范 + Q-filtered BC**（DDPG 与 SAC 两个
  算法口径都跑了）。只剩 `ddpg_activetrack.sh`（DDPG × ActiveTrack）没做 ——
  那一个是稠密奖励，HER 那套配置直接套不上。

---

## 三、表 A：PSM 六任务

| 方法 | NeedleReach | NeedlePick | GauzeRetrieve | PegTransfer | NeedleRegrasp | BiPegTransfer |
|---|---|---|---|---|---|---|
| 随机 | 0/50 | — | — | — | — | — |
| SAC+HER（25k 步） | **45/50** | 0/50 | 0/50 | 0/50 | — | — |
| SAC+HER（1e5 步） | — | 0/50 | 0/50 | 0/50 | — | — |
| HER+DEMO（100 示范，1e5 步） | — | **0/50** | — | **0/50** | — | — |
| BC（100 demos） | **30/30** | 0/30 | 0/30 | 0/30 | — | — |
| 官方 oracle | 10/10 | 10/10 | 10/10 | 10/10 | 18/20 | 18/20 |
| 手工专家 | 10/10 | 10/10 | 10/10 | 10/10 | 59/60 | 39/40 |
| **LLM（零样本）** | **10/10** | **10/10** | **10/10** | **9/10** | **3/10** | **2/10** |

读法：

* **SAC+HER 45/50 是压线成功**。`mean_return=-47.44`、每步 -1、成功得 0，
  说明平均第 47 步才第一次成功，回合上限就是 50。同一批权重换成更短的回合
  会明显掉。这也是为什么表头要写回合长度。
* **BC 30/30 不等于「BC 比 SAC 好」**。BC 用的示范来自同一个 oracle，学的就是
  那条白盒轨迹；SAC 只有稀疏奖励。两者不可直接横比。
* **官方 oracle 在双臂上不是满分**：NeedleRegrasp 18/20（seed 3、10 失败）、
  BiPegTransfer 18/20（seed 4、5 失败）。这工作在 SurRoL 源码里，不是我们的
  wrapper 造成的 —— 手工专家在同区间做到 59/60 与 39/40，超过了它。
* **LLM 的数字要分两半看**：单臂 39/40（0.975），双臂 **5/20（0.25）**。
  同一套原语上手工专家是 98/100，所以差的不是接口，是模型执行长时序程序的
  纪律 —— 7 次 NeedleRegrasp 失败里 6 次死在同一个「交接」动作上。
  详见 [play-runs.md](play-runs.md)。
* **三个长时序单臂任务是 0，而且加到 4 倍步数还是 0。** NeedlePick /
  GauzeRetrieve / PegTransfer 的 SAC+HER 在 25k 与 1e5 步上都是 **0/50**，
  `mean_return` 精确等于 `-50.0`（每步 -1、从未成功过一次，连"接近"都没有）。
  1e5 步已经是 SurRoL 官方三个脚本的预算（`her_ecmreach.sh` 等全是
  `--num_timesteps=1e5`），所以**不能**用"跑得太少"来解释这一行。
* **但这也不等于「SAC 不行」。** 口径差三处，见第五节「五·一」：
  实现不同（SB3 vs OpenAI baselines）、批量不同（256 vs 1024）、
  官方对 NeedlePick 本来就用 HER+示范而不是纯 HER。
  这一行能支撑的结论只有一条：**在 CPU 可承受的纯 HER 预算内，这三个任务没有解出来。**
* **HER+DEMO 也救不回来，而且这不是「官方配方不管用」。** 这是 SurRoL 官方
  三个脚本里唯一在 PSM 上跑通的一支（论文 NeedlePick **81.3±1.5%**），我们在
  SB3 上按同一语义重实现了四种变体，1e5 步全是 0/50。差的是算力与实现
  （batch 1024 vs 256、官方**修改版** baselines、GPU），不是思路 —— 详见
  下面「三·二」。
* **BC 同样三个 0/30，但原因不是拟合失败。** 训练 MSE 只有 0.006–0.022
  （拟合得很好），闭环却是 0/30。逐维拆开后是两个不同的失效模式，
  见下面「三·一」：NeedlePick 死在 yaw 通道，
  另外两个死在误差累积。
* **双臂的 RL/BC 仍然是空的**（4 个格子），以及 GPU 规模下的 SAC。
  要填见下面第五节。

---

## 三·一、BC 为什么是 0/30：两个不同的失效模式

三个任务的 BC 都是 **0/30**，但训练 MSE 只有 0.0059 / 0.0116 / 0.0217 ——
网络在专家走过的状态上是准的。所以不是「没学会」，得看闭环里从哪里开始偏。

诊断方法（[diagnose_bc.py](../repro/code_as_action/diagnose_bc.py)）：让 BC 自己
走闭环，但**在同一步**再问一次官方 `get_oracle_action()`。两者之差
`||a_bc - a_or||` 就是「此刻 BC 该做的」和「专家此刻会做的」差多少。
如果这个差从第 0 步就大，是策略本身的问题；如果前几步小、后几步变大，
是误差累积。

| 任务 | 前 3 步 L2 | 中段（10–20） | 末段（30–50） | 首次 > 0.3 | 判定 |
|---|---|---|---|---|---|
| NeedlePick | **0.167** | 0.174 | 0.246 | **step 0** | yaw 通道 |
| GauzeRetrieve | 0.058 | 0.227 | **0.487** | step 18 | 误差累积 |
| PegTransfer | 0.099 | **0.980** | **1.166** | step 8 | 误差累积（最重） |

（每个任务 3 局，seed 30000–30002。）

### NeedlePick：yaw 通道被 MSE 平均掉了

把第 0 步逐维拆开，xyz 三维和夹爪都几乎一致，**只有第 4 维（工具偏航）差 4 倍**：

```
a_bc = [0.2425, -0.4170, -0.1714, -0.0948, 0.5035]
a_or = [0.2282, -0.4000, -0.1645, -0.4000, 0.5000]
                                   ↑ yaw
```

前 3 步的逐维平均绝对误差是 `[0.009, 0.016, 0.010, 0.280, 0.002]` ——
xyz 在 0.01 量级，yaw 是 0.28。

原因在示范数据的分布：NeedlePick 的 yaw 是**稀疏双峰** —— 87.3% 的样本
`|yaw| < 0.05`（不转），只有 6.2% 是 `|yaw| > 0.35`（猛转 -0.4）。
MSE 回归在双峰上会输出**均值**，于是需要猛转时只给出 -0.09，转速只有专家的
四分之一。转向被拖慢，后面全跟不上。

**这是回归器处理「开关型」通道的结构性缺陷，不是数据量问题。**
反证：GauzeRetrieve 的 yaw 在示范里 **100% 恒为 0**，完全不参与，
它照样是 0/30 —— 所以三个任务不能都用 yaw 解释。

### GauzeRetrieve / PegTransfer：典型的误差累积

前 3 步偏差很小（0.058 / 0.099），中段迅速放大（0.227 / 0.980），
首次越过 0.3 分别在第 18 步和第 8 步。PegTransfer 最重，末段 L2 到 1.17、
连夹爪指令本身都错了 0.47 —— 它已经跑到一个和专家完全不同的状态上，
这时候「专家在这一步会怎么做」本身也失去参考意义了。

### 为什么这条对 LLM 是加分项

同一批任务上 LLM 是 10/10、10/10、9/10。差别不在「知识多少」，在**执行形态**：

* BC 学的是一个**连续回归器**，把「转 / 不转」两个模态平均掉了；
* LLM 写的是**分段程序**（`move_to(..., target_yaw=object_yaw)` 然后
  `move_to(..., step_clip=0.3*u)` 下降），模态切换是显式的调用边界，
  不存在被平均的中间态。

也就是说：**「多阶段 + 开关型通道」这类任务，恰好是 code-as-action 相对
行为克隆的结构性优势所在**，而不是碰巧多跑了几个 seed。

---

## 三·二、官方跑得最好的一支，以及我们为什么还没复现出来

SurRoL 官方 `run/` 下只有三个脚本，方法各不相同：

| 脚本 | 方法 | 任务 | 步数 |
|---|---|---|---|
| `her_ecmreach.sh` | HER（纯） | ECMReach | 1e5 |
| `herdemo_needlepick.sh` | **HER + 100 示范 + Q-filtered BC** | NeedlePick | 1e5 |
| `ddpg_activetrack.sh` | DDPG | ActiveTrack | 1e5 |

论文对这三支的结论很不客气：

* **ECM 任务纯 HER 就够** —— "the agent can successfully capture the
  complicated action-observation relationship using HER"；
* **PSM 任务纯 HER 不够** —— "**HER alone cannot solve all tasks within the
  given time horizon**"，必须上 "HER+DEMO with Q-filtered behavior cloning"；
* 论文给 PSM 的**唯一精确数字**是 NeedlePick：**81.3±1.5%**
  （Table III，Interact 设置，3 个训练策略 × 每策略 200 局）；
* 正文另说 HER+DEMO 能在 "50 epochs of training" 内解出 PegTransfer 等任务；
* 真机：GauzeRetrieve 96%（25 局）、NeedlePick 86%（43/50）、StaticTrack 90%。

**这正好解释了我们此前的 0/50**：纯 HER 在三个长时序单臂任务上是 0，和论文
说的「纯 HER 解不了 PSM」是同一个结论 —— 不是我们的 wrapper 坏了。

那 HER+DEMO 呢？我们在 SB3 上把官方配方重实现了一遍
（[train_her_demo.py](../repro/train_her_demo.py)），1e5 步、100 条 oracle 成功示范。
四种变体，两个任务：

| 变体 | NeedlePick | PegTransfer | NeedlePick 训练时长 |
|---|---|---|---|
| SAC + HER + DEMO + Q-filtered BC | 0/50 | 0/50 | 2.9 h |
| DDPG + HER + DEMO + Q-filtered BC | 0/50 | 0/50 | 0.9 / 1.1 h |
| DDPG + HER + DEMO（示范只进 buffer，不加 BC） | 0/50 | — | 0.8 h |
| DDPG + HER + DEMO + BC（修掉广播 bug 后） | 0/50 | — | 0.8 h |

**八组数字全是 0/50，`mean_return` 精确 -50.0** —— 一次都没成功，连"接近"都没有。
训练全程 `ep_rew_mean` 也恒为 -50，说明连探索都没碰到过成功。

### 为什么是 0，而官方是 81.3%

四处口径差，按重要性排：

| 项 | 本仓库 | SurRoL 官方 |
|---|---|---|
| 实现 | SB3 `DDPG` / `SAC` + `HerReplayBuffer` | **修改版** OpenAI baselines（README 原文 "baselines (modified)"） |
| batch size | 256 | **1024** |
| 并行环境 | 1（PyBullet 单 client） | 2（`--num_env=2`） |
| 示范 | 100 条 oracle 成功轨迹（现场采） | 100 条同脚本采的 `.npz` —— **仓库里没提供** |
| 硬件 | CPU（~23 步/秒） | NVIDIA TITAN RTX |

最要命的是 batch：demo 一共 3967 条 transition，占 1e5 步总 buffer 的 4%；
batch=256 时一个 batch 平均只抽到 **10 条示范**，batch=1024 时是 41 条。
而 BC 项自身权重只有 `prm_loss_weight=0.001` —— 这个量级下 demo 信号基本被
在线数据淹没。官方还额外有 `--random_eps=0.1 --noise_eps=0.1` 的探索噪声配比，
我们只能用一个 `sigma=0.1` 的高斯噪声近似。

**所以这八组数字能支撑的结论只有一条**：

> 在 CPU、单环境、batch 256、1e5 步的预算内，SB3 上复现不出官方的
> HER+DEMO 效果。

它 **不能** 支撑「HER+DEMO 不管用」，也 **不能** 支撑「SurRoL 的 NeedlePick
不可解」—— 同一个 wrapper 上 oracle 10/10、手工专家 10/10、零样本 LLM 10/10。

要真正复现 81.3%，缺的是算力不是想法：GPU + 官方修改版 baselines，
或者 SB3 上把 batch 提到 1024、并行环境开到 2（CPU 单核下约 4 h/任务）。

### 一个值得记下来的实现坑

Q-filter 的 mask 与逐样本 BC 误差如果形状不一致（`(B,1)` vs `(B,)`），
torch 会广播成 `(B,B)`：`bc_loss` 被放大 `demo_batch_size` 倍，同时
**Q-filter 完全失效**（退化成「对所有示范无差别回归」）。第一版 DDPG 就栽在
这里 —— `bc_loss` 显示 137，正好 ≈ 128 × 1.07；修复后是 1.11。
所以看训练曲线时，`bc_loss` 的量级本身就是个检查项：单维动作 MSE 的上界是
`(2)^2 = 4`，超过 4 一定是归一化或形状出了问题。

---

## 四、表 B：ECM 四任务

ECM 是内窥镜相机臂（4 关节、无夹爪、无工件），和 PSM 不是同一种机器人，
单独一张表。

| 方法 | ECMReach | MisOrient | StaticTrack | ActiveTrack |
|---|---|---|---|---|
| 随机 | 0/30 | — | — | — |
| SAC+HER（25k 步） | **5/50** | — | — | — |
| SAC+HER（50k checkpoint） | **4/50** | — | — | — |
| BC（100 demos） | **10/30** | — | — | — |
| 官方 oracle | 20/20 | 16/20 | 9/10 | 10/10 survived |
| 手工专家 | 40/40 | 40/40 | 40/40 | 10/10 survived（mean 2.07 px） |
| **LLM（零样本）** | **10/10** | **10/10** | **10/10** | **10/10** |

读法：

* **ECMReach 是这张表里信息量最大的一行**：SAC+HER 25k 步只有 5/50，训到 50k
  还是 4/50，BC 也只有 10/30，而 LLM 零样本就能过。这个任务的动作空间
  「钝」（3 维、每步 IK、实测一步只走 commanded 的 87%），对 RL 不友好，
  对「读文档 → 写闭环程序」反而友好。**这正是 code-as-action 想说明的事。**
* **MisOrient 只有 oracle 与专家两行**，因为它的成功量是角度，不是位置，
  RL 那一套没在上面跑过。空着。
* **StaticTrack / ActiveTrack 的 oracle 不是满分**：StaticTrack seed 6 失败
  （目标一开始就在视野外，质心 1.279 NDC）；ActiveTrack 的检测只看「是否跟丢」。
  专家策略用「比例 + 速度前馈」在这两项上都做满了。
* **LLM 在这 4 个任务上全是 10/10**，包括两个只有图像闭环才能判分的跟踪任务。
  ECM 的原语少（4 个）、状态空间小、每次 `cvc` 的反馈直接给像素误差，
  这正是「读文档 → 写闭环程序」最擅长的形态。

---

## 四·五、把两张表合起来看

| | 单臂 PSM | 双臂 PSM | ECM 运动 | ECM 跟踪 |
|---|---|---|---|---|
| 官方 oracle | 40/40 | 36/40 | 36/40 | 19/20 |
| 手工专家 | 40/40 | 98/100 | 80/80 | 50/50 |
| SAC+HER（CPU 预算） | 45/50（25k）· **0/150**（25k）· **0/150**（1e5） | — | 19/130（仅 ECMReach） | — |
| BC（100 demos） | 30/30 · **0/90** | — | 10/30（仅 ECMReach） | — |
| **LLM（零样本）** | **39/40** | **5/20** | **20/20** | **20/20** |

这四列读出来的结论是：

1. **凡是「状态小、原语少、反馈稠密」的任务，LLM 一次都不用训练就到了 oracle 水平**
   （ECM 两列 40/40）。
2. **凡是「多实体、长时序、一次失误即不可恢复」的任务，零样本 LLM 明显掉下来**
   （双臂 5/20），而同一套原语的手工专家是 98/100。
3. 所以这套接入的边界不在「能不能调用物理原语」，而在「能不能把一串正确的原语
   按正确顺序、带正确参数执行完」。


---

## 五、空着的格子

诚实清单。按「补起来的性价比」排序：

| 缺口 | 需要什么 | 成本 |
|---|---|---|
| ~~SAC+HER × 3 个长时序单臂任务~~ | ✅ 已补：25k 与 1e5 均 0/50（见上） | 已完成 |
| SAC+HER × 双臂两任务 | 10 维动作；HER 的 goal 语义要先确认（goal 在杆上还是销钉上） | 高 |
| SAC+HER × 3 个 ECM/跟踪任务 | `ActiveTrack` 用稠密奖励，得改 `her` 配置，不是直接套 | 高 |
| BC × 双臂 | 先要有 oracle 示范；双臂 oracle 本身不是满分（18/20） | 中 |
| ~~HER+示范、DDPG（官方另两支）~~ | ✅ 已补：HER+DEMO 四种变体、1e5 步，均 0/50（见「三·二」） | 已完成 |
| **官方配方的忠实复现（batch 1024 + 2 环境）** | 本仓库只做到 batch 256 / 1 环境；这是「三·二」里 0/50 与官方 81.3% 之间**唯一还没排除**的口径差 | **需要 GPU**，或 CPU 上 ~4 h/任务 |
| **GPU 规模下的 SAC（1e6+ 步）** | 本项目只在 CPU 上跑过 | **需要 GPU** |
| **所有任务的「不同模型」对比** | 换 `--model` 重跑 `play_suite` | **卡在平台侧**（见下） |

### 五·一、为什么不能把 0/50 读成「SAC 不行」

三个任务在 25k 和 1e5 步上都是 0/50，看起来很绝对。但和 SurRoL 官方脚本比，
至少有三处口径不同，每一处都可能单独决定成败：

| 项 | 本仓库 | SurRoL 官方 `run/` |
|---|---|---|
| 实现 | SB3 `SAC` + `HerReplayBuffer` | OpenAI baselines `--alg=her` —— 注意它底层是 **DDPG + HER**，不是 SAC（本仓库在「三·二」里补了 DDPG 口径，仍是 0/50） |
| 并行环境 | 1（PyBullet 单 client） | 2（`--num_env=2`） |
| batch size | 256 | 1024 |
| 步数 | 25k / **1e5** | 1e5 |
| NeedlePick 的监督 | **纯 HER** | **HER + 100 条示范**（`--bc_loss=1 --q_filter=1 --num_demo=100`） |
| 硬件 | CPU | GPU |

最关键的是倒数第二行：**官方对 NeedlePick 自己就没打算用纯 HER 解**，
而是 HER + 示范 + BC loss + Q filter。所以「纯 HER 在 NeedlePick 上 0/50」
并不与官方结果矛盾 —— 它只说明纯 HER 不够。而加上示范之后我们**仍然**是 0/50，
那一层差在哪，见「三·二」。

因此这一行的正确读法是：

> 在 CPU 上、单环境、纯 HER、≤1e5 步的预算内，SAC 在三个长时序单臂任务上
> 没有解出来；同一环境与同一原语集上，零样本 LLM 是 29/30。

**不能**读成「SAC 不如 LLM」，也**不能**读成「这三个任务 RL 做不了」。
要得到后一个结论，需要 GPU 上 1e6+ 步、且按官方配方加示范 —— 那是本仓库
没做的工作，就是上表里「GPU 规模下的 SAC」那一行。

顺带一个可复用的观察：**NeedleReach 的 45/50 有一半是任务短带来的**。
它 7 步就能到目标，稀疏奖励下随机探索很容易撞上；三个 0/50 的任务要 30–40 步，
同样的探索量撞不到。所以「短任务上 RL 有效、长任务上无效」在本仓库的 CPU
预算下可能只是**探索效率**的差别，不是方法优劣。

最后一行值得单独说：**本仓库的 LLM 数字只代表 `deepseek/deepseek-v4.1-flash`
一个模型**。要变成「LLM 方法」的一般结论，至少得跑 2–3 个模型。

`play_suite.py` 的 `--model` 已经是参数，换模型不需要改代码 —— **但当前环境里
只有这一个模型被开通**。实测 8 个候选（`runs/model-probe/`），除
`deepseek/deepseek-v4.1-flash` 外全部返回 `400 unknown or unpriced model`，
连去掉 vendor 前缀的同名模型也不行，说明是精确字符串白名单。要换模型，
得先在平台侧开通；调用链与凭证归属见
[play-runs.md](play-runs.md#模型接入路径与可用性)。

---

## 六、怎么复现

```bash
export PYTHONPATH=$PWD:resources/external/PyRUA-Lean-main/src

# #1 随机 / #2 SAC+HER / #3 BC
# 短任务：25k 步就到 90%
envs/surrol-py311/bin/python -m repro.train_sac_her --task NeedleReach --steps 25000
envs/surrol-py311/bin/python -m repro.bc_oracle  --task NeedleReach --demos 100

# 三个长时序单臂任务：SAC+HER 25k 与 1e5 均 0/50，BC 0/30
# 超参固定为 n_sampled_goal=8 / learning_starts=5000 / ent_coef=0.1，
# 与 NeedleReach 那条 45/50 完全一致；只有步数变。
for t in NeedlePick GauzeRetrieve PegTransfer; do
  envs/surrol-py311/bin/python -m repro.train_sac_her --task "$t" --steps 25000 \
      --eval-episodes 50 --n-sampled-goal 8 --learning-starts 5000 --ent-coef 0.1
  envs/surrol-py311/bin/python -m repro.train_sac_her --task "$t" --steps 100000 \
      --eval-episodes 50 --n-sampled-goal 8 --learning-starts 5000 --ent-coef 0.1 \
      --run-tag 1e5
  envs/surrol-py311/bin/python -m repro.bc_oracle --task "$t" --demos 100 --eval-episodes 30
  # BC 的失效模式诊断（逐维拆开 BC 与 oracle 的动作差）
  envs/surrol-py311/bin/python -m repro.code_as_action.diagnose_bc \
      --tasks "$t" --episodes 3
done

# 官方那一支：HER + 100 示范 + Q-filtered BC（对应 run/herdemo_needlepick.sh）
# 官方 --alg=her 在 baselines 里是 DDPG+HER，所以 --algo ddpg 才是原配方
for t in NeedlePick PegTransfer; do
  envs/surrol-py311/bin/python -m repro.train_her_demo \
      --task "$t" --algo ddpg --demo-mode bc --demos 100 \
      --steps 100000 --eval-episodes 50 --run-tag 1e5
done
# 消融：示范只进 replay buffer，不加 BC 正则
envs/surrol-py311/bin/python -m repro.train_her_demo \
    --task NeedlePick --algo ddpg --demo-mode buffer --demos 100 \
    --steps 100000 --eval-episodes 50 --run-tag buf1e5
# 换算法口径：SAC + HER + DEMO + BC
envs/surrol-py311/bin/python -m repro.train_her_demo \
    --task NeedlePick --algo sac --demo-mode bc --demos 100 \
    --steps 100000 --eval-episodes 50 --run-tag 1e5

# #4 官方 oracle
envs/surrol-py311/bin/python -m repro.code_as_action.oracle_ceiling --seeds 0-9

# #5 手工专家
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy   --seeds 0-9
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_bimanual --seeds 0-19
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_ecm      --seeds 0-39
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_track    --task StaticTrack --seeds 0-39

# #6 LLM：10 任务 × 10 seeds（需要模型凭证与已安装的插件）
envs/surrol-py311/bin/python -m repro.pyrualean_plugin.install
envs/surrol-py311/bin/python -m repro.code_as_action.play_suite --seeds 0-9 --resume
envs/surrol-py311/bin/python -m repro.code_as_action.play_stats
```