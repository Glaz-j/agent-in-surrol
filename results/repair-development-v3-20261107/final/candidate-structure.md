# v3 PegTransfer 首轮候选：只读结构审查

仅读取 root 指定归档 `_internal/archive-78ba27d-repair-v3-checkpoint30/runs/repair-development-v3-20261107/` 内的 `source_bundle.json`、五个 `PegTransfer_*_r0/terminal.json` 及对应 `policies/*.json`。未读取 live final、运行代码、API、仿真或 Git。本表是代码结构描述；“accepted”仅转述该归档首轮终态，独立 raw gate/终局 40-case 审计仍是另一个步骤。

五个候选的直接父都是完整 P0 policy 对象 SHA `9ae4a21fb35ec49c87b4b4c4b7f2b67ccc42697057308f5fd48eedfa00213f37`。P0 的源为 `PegTransfer_s0_cells`，固定 assistant 序列 hash `b71766e9a71db02ff2aaeb48d4ccd86219fa15feb45bea6c28b1a21ac1d573b6`。五个候选均是首轮接纳版本，不包含第二轮被拒的替代程序，也不据 final 结果挑选代码。

## 共同结构与 P0

P0 已是 **live-state 程序**：首 cell 读当局 `grasp_point/world_scale/object_yaw`，携带预抓取高度，第三 cell 重新读 `place_point`；并非把 seed-0 完整 xyz 动作轨迹硬编码。其流程是 hover+turn → descent → close → lift → elevated carry → release，分在三个 Python cells 中，最后固定 finish。除释放前 `if not robo.done` 外，没有用 `reached` 或 `holding` 分支阻止后续操作。hover/descent/lift/carry 的上限分别为 13/10/10/**9**，close/release 为 4/6 步；`yaw=object_yaw+pi`。

五个候选都保留同一宏观抓放套路、原生 `move_to/set_gripper/state`、派生 `grasp_point/place_point`、高位释放，以及以 `world_scale` 换算的领域常量。它们共同新增阶段终止检查、接近/下降到位检查、抬升后的抓持确认和释放前到达/抓持确认；都不把闭爪后的 `holding=False` 立即当失败，而先抬升再检查。都用剩余步数重新分配搬运上限，摆脱 P0 固定 9 步 carry。各自保留了不同的缓冲与退出取舍。

## 五候选的具体区别

| 条件 / policy SHA 前缀 | live 状态与姿态 | 预算和搬运上限 | 不到位/抓持判断 | 继续或重试 |
|---|---|---|---|---|
| **B2** `466850693fa668fb…`；2 cells（helper、执行） | 初始 grasp 固定；抬升后刷新 place；取当前 tool yaw 最近的等价 object yaw（模 π）。 | hover/descent/lift 为 13/10/10，分别保留 30/23/12 步；carry `min(50, steps_left-6)`；释放 6，尚未结束可再给最多 6 步 settle。hover speed=1.0u、tol=0.04u。 | hover/下降不到位即停；抬升 holding 必须真。lift 未 reached 时，只有实际 z≥原 g.z+3.0u 才采用已达到的较低高度继续；carry 未 reached 或失去 holding 不释放。 | 没有重新抓取循环。hover 的 angle 未 reached 时，后续下降不再请求该旋转；额外 open-jaw 步是 settling，不是再抓取。 |
| **B3** `500b37f960ae711ef…`；1 cell | 初始 grasp 固定；取最近等价 yaw；high 上限 `0.745*scale-0.02u`，hover 为 g.z+2.0u。抬升后刷新 place，缺失时退回 desired_goal。 | hover 12、可补 3；descent 8（0.4u）；闭爪前至少余 20；lift 12；carry `min(50, steps_left-6)`；释放最多 6，再 settle 最多 4。 | 抬升后必须 holding；lift 未 reached 但实际高度≥g.z+2.5u 时允许继续。carry 未 reached/holding 丢失不释放。 | 有一次 hover **位置续做**，不再传 angle；无完整再抓取。代码注释将该分支解释成旋转停滞，但静态审查不能证明真实触发原因。 |
| **B4** `7538ef8f52183719…`；1 cell | 保留 P0 的 `object_yaw+pi`、2.5u hover、3.5u high；lift 后刷新 place，缺失可用 desired_goal。 | hover/descent/lift 保留 13/10/10 并按 remaining 截断；carry 给 **steps_left-2**；release 最多 6，未结束且不 holding 可再 settle 最多 6。 | 三次阶段运动都要求 reached，lift 后和 carry 后都要求 holding；没有达到目标时保留夹持并提前结束。 | 没有 hover/transport 续做和再抓取循环。剩余 2 步是最低保留，不等于保证能执行完整 6 步释放/沉降。 |
| **C1** `257934685d98c68d…`；1 cell | P0 姿态/高度基本保留；读取初始 place 计算并**打印**平面估计；真正 carry 前用实时 tip/place 的 3D 距离。 | carry 首次 cap=`min(steps_left-2, ceil(distance/(0.8u))+3)`；release 最多 6。最初的 `travel_estimate` 仅打印，不参与控制预算。 | hover/descent/lift 到位且 lift 后 holding 才继续；释放要求最终 transport reached 且 holding。 | 首次 carry 未到位、仍 holding 且剩余>2 时，再用 `steps_left-2` **继续相同目标一次**。打印前一 residual，没有比较是否取得进展来决定该续做；无再抓取和额外 settle 调用。 |
| **A1** `e2ae713022c3ba94…`；1 cell | 最近等价 yaw；每次抓取尝试重新读 grasp，hover 后和下降间刷新目标；high 限为 `0.745*scale`。carry 后再读 place，必要时改正目标。 | hover 14；两段下降为 5（到 g.z+0.5u）+4，必要时补 2；close 4/lift 10。carry cap=`min(ceil(live_distance/(0.8u))+2, steps_left-1)`；放置修正最多 3 且保留 1；release 最多 6，可再 settle 最多 3。 | 不盲目下降/闭爪；抬升未 reached 但已 holding 时直接停，不接受低高度 carry；carry 与末端 place 修正都需到位且 holding。 | 唯一有 `for attempt in range(2)` 的**最多两次抓取尝试**：第二次要求 remaining≥20，先开爪1步；失败接近/下降或 lift 后无 holding 可进入下一轮。另有短下降续做及一次 place-target 修正。没有失败后重开环境。 |

这里 `u=0.01*world_scale`；数值是代码参数，不是测得的实际消费。原语可能成功提前停止、到达容差、受阻或触及环境 horizon，因此不能把各 max_steps 相加当成真实轨迹成本。

## 能证明和不能证明什么

静态可以证明：每个程序使用了哪些公开状态、哪些条件控制后续调用、每个局部预算公式、是否有有限重试、是否保留源流程、是否存在固定 case/seed 分支。在这些代码中没有看到 seed/case ID、reset、直接 backend/contact 读取或网络调用；这只是本次代码阅读结论，不替代冻结 checker/运行期访问审计，也不是完整安全证明。保留的高度、速度、释放套路及派生点仍是领域知识，不应称为无专家方法。

不能从代码证明：某个 guard 在哪些场景真正触发、预算是否足够、抓取或 place 修正是否改善结果、早停是否降低失误、为什么某方法优于另一方法、最终 40 场成功率或无回归。拒绝在未到位处释放可能只把一种失败改成提前停止；距离除以 step_clip 的估计不保证实际 servo 所需步数。A1 多做反馈/修正也可能消耗更多步数，不能凭代码长度或分支数量断言更稳。

B2 没有开发反馈输入也生成了多项类似 guard；五者共享结构可能来自同一父程序/API/knowledge 与模型先验。不能把共有改动归因于某种 trace 或测试选择条件，更不能用这一次随机生成反向证明因果。五个首轮都接纳仅说明所选七对 gate 上的判据，完整 40-case 结果仍必须原样保留退化案例。模型 finish 的 status 均写为 success（多含“提交程序、不声称新运行成功”的说明），它不是评价器；P0 的固定 finish 文本同样不能为新场景判分。

终局审计时应将本表与实际完整 lineage/gate、每任务方法40个 initial IDs 和原始 backend verdict 对接，公开哪些结构分支在真实 ledger/反馈中可证实发生；本次不做这一步，也不提出人工修复方案。
