# 阶段 1 可行性报告：LLM code-as-action 驱动 SurRoL

**结论**：成立。在不申请 GPU、纯 CPU、单发（无重试、无人工修复）的条件下，
模型写出的 `run(robo)` 程序在 SurRoL 三个手术机器人任务 × 10 个随机种子
上拿到 **29/30**，与官方脚本专家（30/30）、手写专家策略（30/30）基本持平。
唯一失败是模型的 API 误用（0 步崩溃），**没有任何一例是物理/规划失败**。

- 日期：2026-11-02
- 模型：`deepseek/deepseek-v4.1-flash`（关闭 thinking）
- 环境：PyBullet DIRECT（无渲染）、CPU、单进程一 episode
- 代码：`repro/code_as_action/`，结果：`runs/stage1b/`

---

## 1. 这一步到底测什么

PyRUA-Lean 的范式是 **code-as-action**：模型不逐步输出动作，而是在开局写一段
`def run(robo)`，之后由沙箱里的解释器全速执行，模型不再参与。

阶段 1 只做**运动层 + 状态观测**，不做视觉。要证伪的命题是：

> 模型能不能仅凭 `state()` 的精确坐标和一份操作手册，写出一个能在 50 步预算内
> 完成 SurRoL 任务的程序？

任务卡里**刻意不给任何初始坐标**（只给单位、该看哪些字段、步数成本），
所以程序必须在运行时调 `robo.state()` 读几何量，硬编码坐标蒙不进去。

---

## 2. 三条基线

| 基线 | NeedleReach | NeedlePick | GauzeRetrieve | 合计 |
|---|---|---|---|---|
| 官方脚本 oracle（`get_oracle_action`） | 10/10 | 10/10 | 10/10 | **30/30** |
| 手写专家策略（同一 `robo` 接口） | 10/10 | 10/10 | 10/10 | **30/30** |
| **LLM 单发** | **10/10** | **9/10** | **10/10** | **29/30** |

步数（成功格 min/中位/max，预算 50）：

| 任务 | oracle | 手写专家 | LLM |
|---|---|---|---|
| NeedleReach | 19/19/20 | 7/7/8 | 13/14/15 |
| NeedlePick | 38/39/43 | 30/33/35 | 30/33/49 |
| GauzeRetrieve | 33/34/35 | 33/36/38 | 33/36/44 |

oracle 那行是关键的**环境对照**：它证明 30/30 是这批种子可达的上限，
不是我们的包装层有运气。手写专家那行证明 `robo` 的三个原语
（`move_to` / `set_gripper` / `state`）本身够用，上限不在接口。
LLM 那行才是被测量的东西。

成本：30 格共 20 914 个输出 token，单格端到端中位 11.1 s（生成 + 执行），
策略本身执行中位 0.18 s。**推理只在开局发生一次**，执行期没有模型调用。

---

## 3. 唯一的失败：API 幻觉，不是能力不足

`NeedlePick seed=2` 在第 7 行崩溃：

```python
print("start", s.task, ...)   # AttributeError: 'State' object has no attribute 'task'
```

`task` 是**机器人**的属性（`robo.task`），模型挂到了**状态快照**
（`s = robo.state()`）上。崩在第一次调用之前，所以 `steps=0`。

这一例的价值在于它说明：单发模式下**没有修复循环**，一次 API 误用就等于丢掉
一整格。30 格里出现 1 次（3.3%），和这类模型在陌生 API 上的首次尝试错误率
相符。阶段 2 若引入"读报错 → 改代码"的一轮修复，这一格大概率能救回来。

另外 3 格触发了沙箱静态审计告警（`probe:getattr`、`private-attr:__name__`），
但都成功完成——告警只是记录，不阻断。

---

## 4. 过程中挖出的四个仿真器事实

这四条都不是从论文里读来的，是插桩测出来的；它们直接决定了成败，也是这阶段
最可复用的产出。

### 4.1 抓取点必须换算 EEF → TIP 两个坐标系

官方 waypoint 写在 **EEF 帧**（link 5，`PsmEnv._get_robot_state` 读的就是它），
而 `move_to` 伺服的是 **TIP 帧**（link 8），两者恒定相差
`0.0102 * SCALING`。不换算会让夹爪停在高 5 mm 处夹空：
`jaw_opening_final` 从 0.16 塌到 0.0。

`state().grasp_point` 已经把这个换算做掉了。**不要在它上面再减偏移**——
多下探 2 mm 就会把工件顶开，GauzeRetrieve 上这一条直接决定 10/10 还是 4/10。

### 4.2 抓取是两阶段的，"闭爪成功"不等于"抓住了"

`set_gripper(True)` 只是让两根手指接触并 latch `_activated`。
真正的刚性约束由 `_step_callback` 在**工件被抬离托盘**之后才创建
（NeedlePick 需要 +0.025 世界单位，GauzeRetrieve +0.0125）。
所以 `holding` 在刚闭爪时必然是 `False`，必须"先抬再查"。

推论：**凡是搬运中的 `move_to` 都必须显式传 `gripper=-1.0`**。
SurRoL 没有 hold 动作，非负的夹爪指令就是张开+释放。

### 4.3 yaw 通道是真的，但只在某些姿态可用

- 满幅 `action[3]` = **30°/步**（实测 0.52 rad/步），此前误判为"惰性"
  是因为我量的是关节 6/7（夹爪手指，正好在旋转轴上）——它们本来就不动。
- 对齐不是可选的：NeedlePick 的针是细长件，夹爪必须以 ~90° 误差横跨它就会
  夹空。同一份策略，去掉 yaw 对齐后 NeedlePick 从 10/10 掉到 **6/10**；
  加回来立刻恢复 10/10。
- **但 yaw 在 GauzeRetrieve 的整个工作空间里完全转不动**（正负指令、
  任意位置增量下 EEF 偏航角都是 0 变化，IK 只解位置不解朝向）。
  一开始的无限等待实现把 50 步预算全烧在等一个不会到来的旋转上，
  纱垫任务从 10/10 掉到 **0/10**。
- 修法：`move_to` 在"位置已到位、而 yaw 连续 3 步无改善"时判定该姿态转不动，
  立即返回并置 `yaw_reached=False`，不再烧预算。这一条是 29/30 里
  GauzeRetrieve 10/10 的直接前提。

### 4.4 三种任务的 yaw 目标并不相同

- NeedlePick / PegTransfer：`object_yaw`（或 `+pi`，夹爪对称，等价）
- GauzeRetrieve：官方写死 `0.0`（扁平纱垫不需要对齐）
- NeedleReach：无工件，不涉及

这件事对模型是不透明的，所以 knowledge 里明确写了"用 `state().object_yaw`，
转不动就接受现状、不要重试"。

---

## 5. 与上一轮 22/30 的对比说明了什么

同一批种子、同一个模型、同一套代码，上一轮是
`NeedleReach 10/10 / NeedlePick 8/10 / GauzeRetrieve 4/10 = 22/30`。
差距的**全部**来自 knowledge 文档里关于 yaw 的错误结论——那一版告诉模型
"工具朝向固定、不可控、不要在对齐上花步数"。

这是一个有意义的观察，但它也暴露了本阶段最大的方法学局限，见下。

---

## 6. 诚实的局限

1. **knowledge 文档里有完整配方**（悬停高度 2.5 unit、下探 3.5 unit 抬升、
   三段式搬运、闭爪 4 步）。模型做的主要是"读懂 + 参数化 + 加守卫"，
   而不是从零发现策略。29/30 应该读作"**给定一份正确的操作手册，模型能可靠
   地把任务翻译成程序**"，不能读作"模型能自己摸索出手术机器人操作"。
   真正的自主性考验在阶段 2（视觉输入、没有给定配方）。
2. **单发、无修复**。一次 API 误用就丢一格，模型没有机会读报错再改。
3. **无视觉**。模型直接读 `object_pos` 这类精确坐标，跳过了感知。
4. **PegTransfer 不在范围内**。它的接触约束以**目标销钉**为参照
   （`obj_z > goal_z + 0.01*SCALING`），工件必须靠摩擦被整段搬运过去；
   实测在 50/60/80/100 步预算下都是 0/6，属于任务机制问题而非预算问题，
   留给阶段 2。
5. **样本量小**。每任务 10 个种子，1 格的差异（29 vs 30）没有统计意义；
   有意义的是"失败类型里没有物理失败"。

---

## 7. 阶段 2 的建议

按投入产出比排序：

1. **加一轮修复循环**（读 `result.json` 的 traceback / `Move.reached=False` /
   `holding=False`，让模型改一次代码再跑）。这是唯一被数据直接指出的缺口：
   30 格里 1 格纯属一次性 API 错误，3 格是 `getattr` 试探。
2. **换成"给目标不给配方"**：knowledge 只保留物理事实（帧偏移、两阶段抓取、
   成本模型），删掉具体高度常数，看模型能否用少量试错自己找到 2.5 unit 的
   悬停高度。这才能把"照方抓药"和"自主规划"分开测。
3. **接入视觉**：把 `state()` 的精确坐标换成分割掩码/深度图，验证范式在
   感知闭环下是否还成立。
4. **PegTransfer 单独攻关**：它是唯一能区分"位置控制"和"接触/摩擦控制"的
   任务，也是 SurRoL 里最接近真实装配的一类。

---

## 8. 复现方式

```bash
# 官方 oracle 上限（约 17 s）
envs/surrol-py311/bin/python -m repro.code_as_action.oracle_ceiling --seeds 0-9

# 手写专家基线（约 19 s）
envs/surrol-py311/bin/python -m repro.code_as_action.selftest_policy --seeds 0-9

# LLM 单发实验（约 338 s）
envs/surrol-py311/bin/python -m repro.code_as_action.generate_stage1 \
    --tasks NeedleReach NeedlePick GauzeRetrieve --seeds 0-9 --out runs/stage1b
```

每格产物（`runs/stage1b/<Task>_seed<N>/`）：`prompt_system.txt`、
`prompt_user.txt`、`response.txt`、`policy.py`、`episode.log`、`result.json`
（含逐次调用台账与沙箱审计结果）。