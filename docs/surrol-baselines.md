# SurRoL 上的分层对照表

把本仓库所有跑过的「方法 × 任务」成功率放在一张表里，**每个格子都带分母**。

这张表存在的理由很实在：单局成败没有意义。`10/10` 和 `45/50` 看起来都像
「很高」，但前者换成 50 局可能是 42–50，后者换成 10 局可能是 7–10。不同方法
的训练量、回合长度、seed 区间又各不相同，所以每个数字后面必须同时跟着
**分母**和**口径**，否则不可比。

> 结论先行：本仓库的 LLM（零样本、code-as-action）在 10 个任务上已经跑满
> 10 seeds/任务，成绩见 [play-runs.md](play-runs.md)。**但 RL 与 BC 只覆盖了
> 2 个任务**，其余 8 个格子在 SurRoL 侧本来是空的 —— 空着就说空着，不拿
> LLM 的数字去填。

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
* **#2 只复现了 SurRoL 官方 `run/` 里的 SAC+HER 一支。** 官方还提供了
  `herdemo_needlepick.sh`（HER + 示范）与 `ddpg_activetrack.sh`（DDPG），
  这两支**本仓库没做**，表里也就没有对应行。

---

## 三、表 A：PSM 六任务

| 方法 | NeedleReach | NeedlePick | GauzeRetrieve | PegTransfer | NeedleRegrasp | BiPegTransfer |
|---|---|---|---|---|---|---|
| 随机 | 0/50 | — | — | — | — | — |
| SAC+HER（25k 步） | **45/50** | — | — | — | — | — |
| BC（100 demos） | **30/30** | — | — | — | — | — |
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
* **8 个格子是空的**，因为它们本来就没有 RL/BC 数据。要填得按任务重新训练，
  见下面第五节。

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
| SAC+HER / BC | 75/80（仅 NeedleReach） | — | 19/130（仅 ECMReach） | — |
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
| SAC+HER × 4 个 PSM 任务 | 每任务 25k–50k 步，CPU 上 20–60 min/任务 | 中（有现成脚本） |
| SAC+HER × 3 个 ECM/跟踪任务 | `ActiveTrack` 用稠密奖励，得改 `her` 配置，不是直接套 | 高 |
| BC × 其余任务 | 先要有 oracle 示范；双臂/跟踪的 oracle 本身不满分 | 中 |
| HER+示范、DDPG（官方另两支） | 官方脚本存在，但没接进本仓库的评估口径 | 中 |
| **所有任务的「不同模型」对比** | 换 `--model` 重跑 `play_suite` | **卡在平台侧**（见下） |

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
envs/surrol-py311/bin/python -m repro.train_sac_her --task NeedleReach --steps 25000
envs/surrol-py311/bin/python -m repro.bc_oracle  --task NeedleReach --demos 100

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