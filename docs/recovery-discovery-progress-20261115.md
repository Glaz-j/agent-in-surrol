# 恢复程序研究：首轮消融结果

A new [omitted-checkpoint diagnostic](recovery-missed-probe-findings-20261115.md) passed its complete native audit: all three targeted single-check episodes succeed, using three new rollouts and no model requests. The historical non-model training probes missed these positive intervention sites.

Latest completed arm: **actions + simple recovery = 215/220**, with five gains and zero regressions against full. See [interaction findings](recovery-interaction-findings-20261115.md) for the paired results and trace evidence. All ten arms have completed (2,200 settled native attempts, zero new model calls). The equal-priority/source-order layout scores 200/220; removing extra checkpoints scores 180/220. The complete audit is running. The body-only replacement scores 210/220 with the same outcomes as full; changing only its monitor to the simple condition then yields 215/220. Final study audit remains pending.

更新：历史完整方案现已逐场精确复现 **210/220**；仅监控与恢复为 **195/220**，仅动作修改为 **180/220**，
原程序为 **160/220**。最新完成的简单恢复组为 **211/220**；其他组合及检查位置对照仍在执行，
尚未完成整项 2,200 场消融的最终审计。

180 场小样本已全部完成并通过[最终审计](../results/recovery-winner-ablation-pilot-v1-20261115/final-audit.json)。
本轮比较历史最好程序的组成部分，尚未训练新算法。三个任务为 NeedlePick、PegTransfer、BiPegTransfer，
每个任务使用 1700、1701、1702 三个初始场景，分别运行正常和强扰动条件，每个变体共 18 场。

这里的“原程序”是此前已生成代码的固定部署，不是早期在线 Astra 99/100 的评测设置。
每局仍受原生 50 步上限约束，恢复动作占用同一预算。

| 变体 | 成功 / 18 | 物理步数 | 状态查询 |
|---|---:|---:|---:|
| 原程序 | 9 | 758 | 120 |
| 只加入记录代码 | 9 | 758 | 120 |
| 仅动作参数修改 | 15 | 714 | 120 |
| 仅历史监控与恢复 | 12 | 768 | 217 |
| 完整历史方案 | 17 | 721 | 201 |
| 简单未到位续执行 | 16 | 759 | 206 |
| 动作修改＋简单续执行 | 17 | 718 | 197 |
| 完整方案仅替换为简单恢复函数 | 17 | 716 | 196 |
| 完整方案仅使用原有检查位置 | 15 | 714 | 166 |
| 完整方案使用最早合法新增检查位置 | 15 | 716 | 180 |

数字来自[完整表格及逐场配对比较](../results/recovery-winner-ablation-pilot-v1-20261115/final-audit.md)。
10 个变体的 180 场执行全部有效，成本已结算；无未知成本、未知监控输出或无效监控证据。
总计 7,342 个物理步、1,723 次状态查询，新增模型调用为 0。历史赢家的生成成本仍属于之前的研究，
不能把本轮零模型调用解释为发现程序不需要成本。

## 已支持的机制判断

记录代码与原程序逐场动作、最终状态、查询次数完全一致，排除了本轮记录装置改变行为的解释。
动作参数修改相对原程序新增 6 场成功、没有回退；完整方案在动作修改之上再新增 2 场成功、没有回退。

简单恢复非常有竞争力：动作修改＋简单恢复与完整方案成功的是同一组 17 场。
只替换恢复函数也保持同一组成功场景，并减少了 5 个物理步和 5 次查询。
这批数据没有显示复杂恢复函数的额外收益。

检查位置的变化则影响结果。原有位置和最早合法位置均只有 15 场成功；历史布局多完成的两场都是
BiPegTransfer 的强扰动场景。该任务的历史布局与最早合法布局均新增两个切点，差异不只是切点数量。
其他任务的实际切点数在审计中单独列出，不把最大切点数等同于实际切点数。

[轨迹定位记录](../results/recovery-winner-ablation-pilot-v1-20261115/layout-mechanism-001.json)显示：
在这两场中，历史布局分别于第 10、11 步、闭合夹爪之前发现接近动作尚未到位，并进行了恢复。
位置对照直到第 18、19 步才触发相关报警，此时最新移动已经到位但仍未持物，恢复没有产生物理动作。
这支持继续研究干预时机；本轮改变的是整个检查布局，还没有单独隔离每一个切点的作用。

## 下一步及当前边界

首轮是开发性小样本，不替代全任务评测。已冻结并发布
[历史复现配置](../runs/recovery-winner-ablation-historical-v1-20261115/manifest.json)：
每个变体重跑原来的 220 场，10 个变体共 2,200 场；其中正常场景为 10 任务 × 10 场，
另有 60 场强扰动和 60 场新型扰动。历史完整方案已完成 210/220，初始状态、物理动作、最终状态与查询次数逐场
精确匹配旧记录，见[完整方案复现比较](../results/recovery-winner-ablation-historical-v1-20261115/full-reproduction-001.json)。
这些已暴露场景不作为新的最终测试集。

历史原程序这一组已完成：160/220，220 场初始状态、物理动作、最终状态和查询次数与旧记录全部一致。
见[已完成分组的复现比较](../results/recovery-winner-ablation-historical-v1-20261115/original-reproduction-001.json)。
增加记录代码的版本也已完成 160/220；其 220 场初始状态、动作、最终状态和查询次数同样逐场精确匹配历史原程序，
见[记录代码版本的复现比较](../results/recovery-winner-ablation-historical-v1-20261115/instrumented-original-reproduction-001.json)。
仅动作参数修改这一组也已完成，220 场均有效，成功 180/220。相对原程序，正常条件从 94/100 提升到 98/100，
强扰动从 41/60 提升到 49/60，新型扰动从 25/60 提升到 33/60，合计增加 20 场成功、没有回退。
该阶段性统计来自[已完成矩阵](../runs/recovery-winner-ablation-historical-v1-20261115/matrices/evaluation/actions_only.json)
及其[结算检查点](../runs/recovery-winner-ablation-historical-v1-20261115/checkpoints/actions_only.json)。
按任务分解，新增成功来自 GauzeRetrieve 的 11 场和 PegTransfer 的 9 场；其余任务没有成功率变化。
物理步数从 11,226 降至 11,067，状态查询仍为 1,080，恢复调用为零。
见[已完成三组的配对汇总](../results/recovery-winner-ablation-historical-v1-20261115/completed-groups-001.json)。
仅监控与恢复和完整方案也已完成，四个核心版本的配对结果如下：

| 版本 | 成功 / 220 | 物理步数 | 状态查询 | 恢复调用 / 有实际动作 |
|---|---:|---:|---:|---:|
| 原程序 | 160 | 11,226 | 1,080 | 0 / 0 |
| 仅动作修改 | 180 | 11,067 | 1,080 | 0 / 0 |
| 仅监控与恢复 | 195 | 11,280 | 1,831 | 72 / 41 |
| 完整方案 | 210 | 11,073 | 1,778 | 48 / 39 |

这四组均保留原来成功的全部 160 场。完整方案相对仅动作修改多成功 30 场，总物理步数多 6 步、状态查询多 698 次；
该统计不把查询次数直接换算为真实机器人的运行延迟。
[五个已完成版本的汇总](../results/recovery-winner-ablation-historical-v1-20261115/completed-groups-002.json)
还包含记录代码版本，所有已完成场景均有效，未发现未知成本或无效监控证据。

[逐场结果交集](../results/recovery-winner-ablation-historical-v1-20261115/component-outcome-patterns-001.json)显示，
8 场 PegTransfer 新型扰动在仅动作修改、仅监控与恢复两组均失败，组合后成功；但 1 场 GauzeRetrieve
新型扰动（场景 1312）仅恢复成功，组合后失败。动作参数与恢复存在有益和有害的相互作用，不能直接把两组增益相加。
这些是整局配对观察，不单独证明某个恢复事件的因果作用。

最新完成的[简单恢复组配对统计](../results/recovery-winner-ablation-historical-v1-20261115/simple-comparison-001.json)
为 211/220，全部有效。相对完整方案，有 5 场新增成功、4 场回退；总物理步数 11,381，比完整方案多 308 步，
查询次数 1,773，恢复调用 106 次、恢复物理步 363。它是强基线，但尚未全面优于完整方案。
该版本同时替换监控表达式和恢复函数、取消动作参数修改，保留赢家检查布局；还需等待只替换恢复函数的对照。
本次先发布其完整矩阵、结算检查点与配对统计，该组逐场原始文件将在后续归档时一起发布。

其他组合及检查位置对照仍在执行；完整方案的逐场复现已经确认，整项研究的最终执行、变体和成本审计仍待完成。

第二阶段的固定候选池运行器、审计和逐步揭示结果的重放工具已实现并通过 9 项测试，尚未运行物理数据采集。
候选池覆盖此前 A 与随机搜索的全部八个提案，以及共同起始候选，不按成绩挑选。
[协议](recovery-fixed-pool-protocol-v1.md)和[冻结配置](../runs/recovery-fixed-pool-v1-20261115/manifest.json)
规定 9 个候选 × 3 个来源程序 × 12 种条件 × 2 个策略，共 648 场、零模型调用。
该批实验只有在完整历史消融通过审计并精确复现原程序与完整方案后才启动。
离线重放只用于隔离选试验的影响，不能充当要求的三次独立模型搜索。
三次独立搜索、条件性的十次扩展、生成反馈对照及跨程序迁移仍未完成。

独立搜索的[反馈隔离和预算调度设计](recovery-search-controls-design-v1.md)已实现基础模块，并与固定候选池工具一起
通过 29 项测试。其中包括真实历史执行证据的重建、无反馈提示对成绩变化保持不变、整包错配反馈，以及从三次扩展到
十次时保留原来的供体关系。无反馈组不能接收按成绩挑选的代码；错配组保留供体代码与其真实执行结果的对应关系。
另设允许更多候选的预算内重采样对照，避免把无反馈方法限制在有反馈方法的诊断开销上。
真实历史反馈的请求打包检查发现原始包为 149,412 字节，超过接口的 128,000 字节上限；现已加入配对代码去重引用、
固定摘录缩减顺序和发送前大小检查。实际历史反馈的打包测试已通过；整个检查没有发起模型请求。
独立搜索的运行器、请求与物理执行重建审计、互不重叠的场景划分，以及三次扩展到十次的筛查门槛现已实现，
见[执行协议](recovery-independent-search-protocol-v1.md)。包含完整模拟调度、失败回合保留、独立预算归属和先冻结全部
胜出程序再筛查的新增检查，共 41 项测试通过；模拟测试不调用真实模型或仿真器，不能作为研究成绩。
两场零模型原生仿真的[预算路由预检](../runs/recovery-search-runtime-preflight-v1-20261115/result.json)已通过：
不同账本的原生执行轨迹相同，也与历史试验中同一场景的动作、最终状态和查询次数相同。两场预检独立计入成本，
不计为独立搜索或新场景成绩。[独立搜索配置](../runs/recovery-independent-search-v1-20261115/manifest.json)已准备并冻结，
包含 9 个开发场景、66 个独立筛查场景和 65 个预编译基线应用；仍需通过完整历史消融与固定候选池准入。
尚未发起独立搜索的模型请求。

新增[机制级文献核查](recovery-discovery-novelty-audit-v1.md)将反事实恢复规则学习纳入必要对照。
后续算法必须证明自动合成多步恢复代码与学习适用条件带来的实际收益，不能仅把已有方法组合后重新命名。
最终新场景评测及第二环境扩展仍遵循原定的稳定性、成本和迁移门槛。
