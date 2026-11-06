# 三个开发失败的重复性确认

按已提交的[固定计划](../../runs/offline-failure-confirmation-20261107/confirmation-plan.json)，每个选定失败只额外执行一次。
**3/3 失败重现，初态指纹与仅去除时间字段的原语 ledger 均逐项一致。**
[完整审计](report.json)包含各局证据哈希和独立子报告；原始记录位于[确认运行目录](../../runs/offline-failure-confirmation-20261107)。

| 任务 | seed | 重复步数 | 初态一致 | 规范化 ledger 一致 | 仍为环境失败 |
|---|---:|---:|---|---|---|
| BiPegTransfer | 4 | 44 | True | True | True |
| PegTransfer | 1 | 49 | True | True | True |
| PegTransfer | 12 | 49 | True | True | True |

本次新增模型调用/tokens/HTTP均为0，新增仿真步数为142。来源生成成本不重复计费。
三次重复不替换原始失败，也不纳入[114/120 开发 bank](../offline-headroom-dev10-39-20261107/development-bank.json)的分母。
这里只确认这三个开发场景的可重复性，不证明所有场景都确定，也未生成修复代码或获得RSI改进。
完成了启动修复比较的失败数量与重复性前置检查；生成、反馈选择、预算和验收流程仍须另行冻结后才运行。
