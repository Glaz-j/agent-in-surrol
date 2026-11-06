# Astra 的 BiPegTransfer seed 4 失败分析

分析日期：2026-11-07。范围：已有日志与源码的只读核对；没有调用模型、重放动作、调参数或修改 adapter。seed 4 已进入 development，不能再作为后续方法的未见测试样本。

**可确认的结论是：Astra 在 arm 1 的初始抓取阶段两次未能带起物体，随后于第 33/50 个仿真步主动结束；专家在同一个 seed 的首次抬升后也没有带起物体。** 两者尚未成功进入交接阶段。现有证据不足以判定是哪一个接触、姿态或约束问题造成失败，也不能证明该 seed 无解，或证明剩余 17 步必然无法恢复。

本轮整体结果见 [Astra 汇总](../results/astra-20261107/report.md)。本文件只分析其中这一局，不把同 seed 的两次失败当作环境不可解的证明。

## 1. 证据来源与可信度

| 编号 | 来源 | 能支持什么 |
|---|---|---|
| A1 | [Astra result.json](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/result.json) | 环境判分、预算、退出方式、模型请求和费用计数。 |
| A2 | [calls.jsonl](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/calls.jsonl) | 实际分发的原语、参数、步数、执行错误；`index` 从 0 开始，文件行号为 index+1。 |
| A3 | [messages.json](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/messages.json) | 工具返回中的 Move/Gripper/State，以及模型发出的动作与解释。工具输出和模型文字不是同一级别证据。 |
| A4 | [cell 1](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/workspace/cell_001.py)、[cell 2](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/workspace/cell_002.py)、[cell 3](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/workspace/cell_003.py) | 实际执行的 Python 顺序、参数和有无条件检查。 |
| E1 | [兼容环境参考记录](../results/environment/20261107-compatible-reference.json) 的 `expert.cells` / `oracle.cells` 中 task=BiPegTransfer、seed=4 | 专家阶段性观测与最终结果；官方 oracle 仅有最终摘要，不能据此定位其阶段。 |
| E2 | [专家原始日志](../runs/setup-20261107/expert-compatible-bimanual-seeds0-9.log) 第 595–631 行 | 专家 seed 4 的原始阶段摘要，与 E1 一致。它不是逐仿真步的接触轨迹。 |

E2 的实际 SHA-256 已与 E1 的 `raw_log_evidence` 核对一致：`cd9946a0997000b51f2c11bbc486bb28502a39e163519726d2ed77a35756753d`。当前 adapter 与 `selftest_bimanual.py` 文件 hash 也与环境参考记录吻合。

现有记录**没有**逐仿真步的 finger contact/body ID、`_activated` 变化、constraint 创建/移除事件或过程视频。`holding=False` 只能说明采样时没有该臂的刚性抓取约束，不能倒推整个动作期间从未接触或从未短暂激活。

## 2. Astra 实际执行了什么

单位：位置/距离为日志中的 world units，角度为 radians。场景 scale=5；不要直接把日志距离称为米。

| 仿真步 | A2 index | 动作及返回 | 可以下的结论 |
|---|---:|---|---|
| 0 | 0–2 | 读双臂状态。物体 base=(2.585,-0.135,3.523)，目标=(2.7,0.065,3.5405)，goal_dist=0.23137。 | 起始尚未完成。 |
| 0→5 | 3 | `move_to_both`：arm 0 预定位，arm 1 到抓取点正上方。两臂返回 reached=True；arm 1 yaw=1.57100，目标=1.57626。 | 接近动作的目标位置/角度基本达到，不代表已接触目标。 |
| 5→9 | 4 | arm 1 下探；position error=0.00052367，reached=True。没有传 `target_yaw`，返回 yaw=1.48521。 | 下探位置达到；该调用没有检查/维持一个显式 yaw 目标。 |
| 9→12 | 5 | 闭爪 3 步：jaw 从 2.7733 到 2.4228，jaws_blocked=True，grasp_constraint=False。 | 存在异常大的夹爪读数；尚不能由此确认夹住了目标。抬升前无约束本身不一定异常。 |
| 12→17 | 6–8 | 抬升到 tip z=3.68793，reached=True；物体 z=3.523，holding=False，goal_dist=0.23027。 | **第一轮未将物体带起。** tip 到位与抓取成功是两个指标。 |
| 17→22 | 9–10 | 重读 live grasp point，下探时显式目标 yaw=1.55748；返回 position error=0.00160979、reached=False，yaw=1.89080、angle_error=-0.33332、angle_reached=False。 | 第二轮下探未满足返回的到位/角度标志。 |
| 22→28 | 11 | 仍无条件闭爪 6 步：jaw 从 1.36683 到 0.94766，jaws_blocked=True，grasp_constraint=False。 | `cell_003.py` 没有根据上一步的两个失败标志分支。 |
| 28→33 | 12–14 | 再抬升，tip z=3.68794，reached=True；物体=(2.57338,-0.14151,3.52304)，holding=False，goal_dist=0.24287。 | **第二轮仍未带起物体，物体反而离目标更远。** |
| 33 | 无新增 robot call | `finish(status="failure")`。17 步剩余，环境 success/terminated/truncated 都未触发。 | 模型主动放弃；不是步数耗尽。 |

A1/A2 的独立计数一致：15 条 ledger 记录，7 次 stateful primitive，共 33 个仿真步；3 个 Python cells 加 1 个 finish，4 次模型请求。请求 errors/warnings 为空，无 sandbox flags，无 API 执行错误，运行约 42.35 秒。`status="completed"` 仅指 planner 正常结束，不代表机器人任务成功。

所有 ledger `ok=True` 表示工具执行没有抛出错误，不能当作抓取成功率。第二次下探就同时存在 `ok=True` 与 `reached=False`。

模型最后的 finish 摘要准确描述了两轮抓取后 holding=False；“17 步不足以再抓取、交接和放置”则是**模型的预算判断**，没有最短路径证明或恢复对照支持。`last_message.md` 保存的是此前的计划“抓取→交接→放置”，不是最终诊断；本局事实上没有执行交接/放置。

## 3. 专家同 seed 说明什么，不说明什么

E1/E2 中专家 seed 4 的关键字段：

- 首次闭爪 `jaw=2.4214, blocked=True`，与 Astra 首轮闭爪的 2.4228 接近。
- 首次抬升 `holding=False`，物体=(2.58422,-0.13339,3.523)，与 Astra 首轮之后的物体位置接近，且同样未升高。
- 专家继续搬运与交接流程：carry 后 obj_y=-0.13339，handoff 时仍约 -0.13338；after_handoff 的 holding0=False。
- 专家最终在 50 步 truncated，goal_dist=0.23034；Astra 则在 33 步主动退出，最终 goal_dist=0.24287。两者退出机制不同。

专家源码 [selftest_bimanual.py](../repro/code_as_action/selftest_bimanual.py) 146 行起的 `expert_bipeg_transfer`，在下探和抬升都显式传了 `target_yaw=yaw1`（197–207 行），读取 lift 的 holding 后仍继续 carry（209–218 行），没有以 `holding=False` 中止或重抓。Astra 首轮省略 yaw 目标是一个动作差异；**专家已经保留 yaw 仍失败，所以“只补 target_yaw 就能解决”没有证据。**

作为已有 development 记录的对照，另外 9 个专家 BiPegTransfer seeds 的首次闭爪 jaw 在 0.1415–0.1739，首次 lift holding 均为 True；seed 4 的 jaw=2.4214 是明显离群值。它值得优先诊断，但样本小且未记录接触对象，不能直接解释为某种确定碰撞。

官方 oracle 的 seed 4 也失败（50 步，goal_dist=0.22983），seed 5 同样失败；它的记录没有阶段信息。三个策略失败增加了“共同的场景/抓取难点”的可信度，但既不能证明三者根因相同，也不能称为 benchmark 性能上限。

## 4. 源码解释与仍待验证的原因

核验源码位于固定 SurRoL checkout，而不是根据模型文字猜测：

成功函数本身要求 XY 距离小于 0.025、Z 误差小于 0.020 world units（`peg_transfer_bimanual.py:77–84`）。日志里的三维 `goal_dist` 是辅助指标，不应把它当作该任务完整的成功判据。

1. `psm_env.py:114` 默认 `_contact_approx=False`。在 `_activate` 的真实接触分支（314–321 行），两根手指 link 6 和 7 都必须接触指定 `obj_id`，才会设置 `_activated`；同时仅当已有 activated<0 才允许激活新臂（296 行）。
2. `_step_callback`（235–264 行）先要求已激活，再要求任务的 constraint 条件，才创建固定约束。BiPegTransfer 的条件（`peg_transfer_bimanual.py:160–163`）是**物体 base 高度**超过 `goal.z + 0.01*SCALING`。本局该阈值为 3.5905，两个 lift 末的物体高度仍约 3.523。工具 tip 已高过阈值没有意义，判断对象是物体。
3. 适配器的 `jaws_blocked` 仅是 `jaw_opening_final > 0.03` 的启发式（`surrol_adapter.py:854–877`），没有核验接触的是目标、peg、邻近块还是其他物体。PSM 的 jaw 读数是两个 finger joint 角度之差（`surrol/robots/psm.py:72–75`），不是目标物体的握持布尔值。
4. 适配器在没有显式 target angle 时，将 angle_error=0 和 angle_reached=True（`surrol_adapter.py:713–718,741–758`）。因此首轮 lift 返回 angle_reached=True 不能用于证明它保持了预期偏航。

| 待验证假设 | 支持线索 | 当前缺失、可推翻条件 |
|---|---|---|
| H1：局部碰撞/抓取几何让双指不能稳定夹住指定物体，可能夹到 peg/邻块或出现夹爪异常 | 首轮 Astra/专家 jaw 均约 2.42，物体未升高；场景有多块物体与 peg | 必须有每指接触 body/link、joint 读数与物体轨迹。若双指始终正常接触目标而仍失败，需转向约束/动力学解释。 |
| H2：目标姿态跟踪不足或接触中姿态偏移影响了抓取 | Astra 第二次下探 yaw error≈0.333 rad，position/angle 标志均未通过却继续闭爪；首次省略 yaw 目标 | 专家显式给 yaw 也失败；需要同一初始状态的一因素对照和接触记录，不能只看 yaw 数值定因。 |
| H3：物体在建立稳定约束前没有被物理夹持带高，或接触在该阶段丢失 | 抬升末 object z 未变，constraint 未存在；源码要求先物理抬升到阈值 | 日志看不到 `_activated`、约束创建/释放时间；不能区分未激活、短暂接触后脱落、或其他力学问题。 |
| H4：代码缺少执行前后条件与恢复分支，浪费有限动作预算 | 第二次下探失败后仍无条件 close/lift；专家未握持仍进入交接；Astra 早退未证实不可恢复 | 加 guard 只能保证更早识别，不能自动保证完成。需同预算测试修复后的动作序列是否真正恢复、是否伤害原成功案例。 |

这些假设可以同时成立。现阶段最精确的分类是 **initial grasp/lift failure + unverified recovery/stop decision**，不是 handoff failure、provider failure 或已证明的 simulator bug。

## 5. 额外发现：任务文字契约有两处不一致

这是源码审计结果，尚无证据将它们认定为本次抓取失败的原因：

- 初始 [card.json](../runs/astra-current-adapter-20261107/BiPegTransfer_s4/card.json) 的 success means 写“both blocks”；来自 host 的 `TASK_SUCCESS`（`surrol_native.py:89`）。实际任务加载多个块但选中一个 `obj_id`（`peg_transfer_bimanual.py:61–68`），成功函数检查该 tracked object 的目标位置（77–84 行）。
- `knowledge/surrol_bimanual.md:138–140` 声称 success 看 link1；当前 task 没有把默认 `_waypoint_goal=False` 改成 True，双臂 `_get_obs`（`psm_env.py:429–445`）因此以 object base 为 achieved_goal。A3 初始 achieved_goal 也确实等于 object base。

后续应在新协议中依据源码统一任务卡、API/knowledge 与评测描述，并对 tools/cells 同步修改。历史结果保留原 prompt/hash；不能悄悄回填。这里不据此建议修改物理 adapter 或按 seed 手工特判。

## 6. 最小诊断与开发反例试验：仅计划，尚未运行

按下面顺序推进，先确认原因再优化代码；每项记录所有尝试，不只保存成功样本。

1. **冻结动作的诊断重放。** 在同一环境各重放一次原 Astra 三 cells 和原专家；如结果不一致，再各增加两次以检查重复性。模型不参与。保持原动作与 50 步上限，只增加诊断记录：每 step 的双指接触对象/点数、joint 6/7 实际值与命令、tip/目标物体姿态、`_activated`、constraint ID 的创建/移除、成功/截断。额外仿真内部字段仅用于离线诊断，不暴露给 agent。失败局最好保留同步录像。
2. **先找第一个分岔。** 比较原始成功的 development 控制例与 seed 4：jaw 何时首次明显离群、是否接触非目标、物体何时与 tip 脱离。Astra 与专家比较动作顺序而不只比较最终 success。若重放轨迹不能对齐，先处理状态保存/随机性/环境 provenance，暂停对单一物理原因的归因。
3. **最多两种单因素修复候选。** 根据步骤 1 的证据选择：例如姿态到位后才闭爪，或抓取失败后基于公开物体位姿重定位再试。禁止固定 `if seed == 4`、硬编码该 seed 的坐标或新私有观测。首次只改变一项，保留同一 primitive 实现、步数/时间上限和相同初始状态；不同时改 offset、速度、闭爪步数与 solver 参数。
4. **最小回归门槛。** 一个失败 development 场景 + 两个此前成功的 development 场景，每候选每场景一次；若出现不确定性再按预先约定重复。报告抓取阶段成功、总任务成功、实际仿真步数、额外诊断/搜索成本。只有修复了反例且未破坏控制例，才进入扩大开发集。
5. **单独检验早退判断。** 对第 33 步状态做固定 17 步剩余预算的开发分支搜索。找到成功分支即可否定“剩余预算必不够”；找不到只能说在给定候选/预算下未找到，不能证明不可能。该实验不改变已报告的原始失败。

开发重放与新增候选都要记入方法的总搜索预算。当前已阅读的 seed 与成功控制例都应标为 development；后续 held-out 集重新声明并隔离。

## 7. 后续方法要形成什么证据

本例适合验证“从失败轨迹提取可执行前后条件→生成小范围程序修复→反例与回归验收”的研究假设，尚不构成创新或提升结果。需要同时满足：

- 以成功的物理状态变化和独立环境判分验收，不能只看无异常、`Move.reached` 或语言自评。
- tools/cells、原始 PyRUA、简单 retry、增加等额采样预算、只加 guard、完整修复方法至少能分离接口、重试、测试与搜索的贡献；原语、知识与可见观测保持对应一致。
- 对修复开发集与独立新 seeds/布局分别报告；至少包含多个失败类型和多任务，而不只救回 seed 4。该轮基线已接近成功率上限，单例由失败变成功不足以支持广泛方法结论。
- 同时报告模型/仿真/验证开销、回归率、每种失败阶段的变化，以及停止策略何时有效。若需要 privileged diagnostic signal，明确它仅是研究诊断工具，还是正式方法输入，并设置对应对照。

所有上述诊断、恢复能力和方法泛化仍待实验；此文不修改 99/100 的原始结果。
