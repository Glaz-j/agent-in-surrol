# BiPegTransfer seed 4：只读物理诊断

日期：2026-11-07。本文补充[已有失败分析](astra-bipeg-failure-analysis-20261107.md)，不修改历史报告或实验结果。
seed 4 已用于开发分析。本次没有模型调用、策略修复、动作参数搜索、物体重置或成功阈值调整，不是新增方法 benchmark。

**最有证据支持的根因候选是：初次抓取下探时，一根手指撞上源 peg，出现严重偏离命令的关节状态，因而无法形成双指目标接触。**
专家与 Astra 的首次抓取都符合这一过程。Astra 第二次尝试曾激活抓取标记，但没有把物体物理抬到建立固定约束的高度。
这解释了观测到的失败链，尚不能证明唯一根因、PyBullet bug、该 seed 无解，或某个修复一定有效。

## 观察器是否改变了原执行

在同一固定兼容环境中，对原专家函数与 Astra seed 4 已记录的三段 Python cells 分别启动三个独立 WSL 进程：

- `off`：不安装动作或物理步 hook，仅保留共同的初始/最终只读快照及原生 ledger。
- `minimal`：逐 `p.stepSimulation()` 读取全场景刚体位姿/速度、关节位置/速度/力矩、抓取状态，记录原 action 与轨迹 hash。
- `full`：保留同样的轨迹读取，额外记录双指接触点、目标/夹爪状态，以及 `_set_action`、`_activate`、`_release`、`_step_callback` 前后快照。

hook 原样调用每个原函数一次；没有额外推进仿真。每个控制步仍含 48 个物理子步，物理步长 `1/240 s`。
每进程由外层 watchdog 限制在 120 秒内；六个进程均 exit 0，未触发 timeout。

| 原策略 | 控制步 | 物理步（minimal/full） | 环境成功 | 最终 goal_dist | 三模式最终状态/ledger | minimal/full 每物理步轨迹 |
|---|---:|---:|---|---:|---|---|
| 手工专家 | 50 | 2400 | False | 0.23034 | 精确相同 | 精确相同 |
| Astra 已记录 cells | 33 | 1584 | False | 0.24287 | 精确相同 | 精确相同 |

三模式初始状态与控制步数也一致；minimal/full 记录到的原 action 序列精确相同，off 没有记录逐步 action。
Astra 原始 15 条 primitive ledger 与重放的对应前缀逐字段一致；
重放另外增加一条统一的最终只读 state 查询。专家已有参考记录的阶段字段、步数和距离全部匹配。

这是对**记录到的轨迹变量**的精确一致性验证。`off` 没有逐步 trace，所以只能与它比较终态和 ledger；
不宣称验证了 Bullet 不公开的内部 solver 缓存。该限制和诊断用途不因 hash 相同而消失。

## 第一轮抓取：接触了 peg，而非双指夹住目标

本场景 ID：arm 1 的机器人 body=`4`；目标块 body=`9`；peg board body=`5`，碰撞发生在 board 的 link=`6`。
这里的 arm 1 是第二个 PSM；finger joints/links 为 `6` 与 `7`。

| 事件 | 专家 | Astra |
|---|---|---|
| finger 6 首次接触 peg | 控制步 8 / 子步 6 / 物理步 342 | 控制步 6 / 子步 3 / 物理步 243 |
| finger 6 首次低于 URDF 下限 -1 rad | 控制步 9 / 子步 31 | 控制步 7 / 子步 25 |
| 最大 jaw opening | 2.7737350361812365 rad | 2.7733013278956595 rad |
| 最大张口时 finger 6 实际角 | -2.4223201695139456 rad | -2.422935212735837 rad |
| 同时 finger 6 命令角 | -0.3490658503988659 rad | -0.3490658503988659 rad |
| 首次闭爪开始 | 控制步 13 | 控制步 10 |
| 首次抓取期间双指同时接触目标的物理采样数 | 0 | 0 |

finger 6 的 URDF 限位为 `[-1, 1]` rad；finger 7 的限位相同。上述异常已经出现在**张爪下探**期间，早于 close 命令。
最大偏移时读取到 finger 6 motor torque 为 `2.0`，与原 `move_jaw()` 设置的控制 force 一致；URDF 的 effort 元数据为 `20.0`，不能把它误当成本次实际控制设置。

首次闭爪后，finger 6 继续接触 peg board，而 finger 7 接触目标块。原 `_activate` 要求两指都接触指定目标，
所以首次抓取没有被激活。专家全程 `_activated=-1`，没有目标固定抓取约束。
原先 `jaws_blocked=True` 的启发式不能区分“夹住目标”与“被 peg 阻挡”。

## Astra 第二轮：曾激活，但没有建立抓取约束

第二次尝试在控制步 23 / 子步 4 / 物理步 1060 首次出现两指同时接触目标。
在控制步 24 的 `_activate` 中，标记由 `-1` 变成 `1`；该事件发生在已完成物理步 1104 后、下一物理步前。
随后部分手指失去目标接触。直到退出，激活标记仍为 1，但 `_contact_constraint` 始终为 None。

| 高度观测（world units） | 专家 | Astra |
|---|---:|---:|
| 全程目标 base 最低 z | 3.5230047168801213 | 3.520467895151982 |
| 全程目标 base 最高 z | 3.5240307872615846 | 3.5261236305259596 |
| 固定约束高度门槛 | 3.5905 | 3.5905 |

原任务条件看的是目标 base 高度，不是工具 tip 高度。两者都未跨过门槛；callback 前后记录没有任何目标抓取约束创建/移除事件。
因此可以排除“已经建立刚性抓取约束，随后又断开”作为这两次重放的失败过程。

## 可以缩小范围，仍不能代替干预试验

- 已有直接证据支持初次下探的 peg 接触、手指异常偏移、未形成双指目标接触，以及第二次物理抬升未越过约束门槛。
- 两个 arm 1 指尖的完整接触记录中没有邻近块接触；这不等于已经穷尽其他机器人 link 的所有碰撞。
- 专家保留显式 yaw 仍复现同类初抓碰撞，不能据此承诺“补一个 target_yaw”即可成功。
- 仍需区分入口位姿/偏航、碰撞几何或 scale、solver/contact/关节限位行为、控制力矩及其相互作用。
  超出 URDF 限位的观测本身不是 PyBullet bug 的证明。本次没有改变任何物理参数来测试这些假设。
- 本次没有额外重放成功 seed 作物理控制例，也没有验证恢复动作；不能推断哪种修复有效或剩余预算必定不足。
- 后续修复主实验应只使用公开 state 和标准执行 trace；本次私有接触诊断不能直接进入无特权 policy 反馈。
  若只编辑独立 task policy，应验证同任务跨场景回归；只有共享可编辑 helper 或技能复用才会产生可测的跨任务回归，不能把互不依赖任务的验收夸大为迁移。

## 数据、hash 与复跑

紧凑证据：[results/diagnostics/bipeg-seed4-20261107.json](../results/diagnostics/bipeg-seed4-20261107.json)。
它包含三模式各自的初始/最终状态 hash、ledger hash、物理轨迹 hash、原 action/接触事件、原始数值、时间索引、日志文件 hash 和进程终态。
完整物理记录保留在本机 ignored 目录 `_internal/diagnostics/runs/seed4-20261107-v2/`，未把大日志放入版本库。

在本机 WSL、仓库根目录执行，输出目录必须换成未使用过的新名称：

```bash
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  _internal/diagnostics/bipeg_readonly_trace.py \
  --out _internal/diagnostics/runs/seed4-recheck-UNIQUE

/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  _internal/diagnostics/summarize_bipeg_trace.py \
  _internal/diagnostics/runs/seed4-recheck-UNIQUE
```

两个诊断脚本目前也在 ignored 的 `_internal/diagnostics/`，等待审阅；其内容 SHA-256 已写入 JSON。
因此以上命令是**本机复跑步骤**，新下载的公开 checkout 尚不包含这些内部脚本和完整日志。

尝试记录：v1 完整观察器在写入 NumPy `bool_` 时发生 JSON 序列化错误，打断了被观察的调用。
v1 全部保留，明确无效，不用于物理归因。v2 只修复日志布尔值转换，重新执行六个进程，未调整策略或仿真。
