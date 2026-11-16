# 固定high/low：100场景配对确认

2026-11-16。协议已随提交`39a6365410`推送，随后启动200局配对执行；本版尚无完整确认结果。完整设计见[确认计划](../../docs/native-budget-confirmation-plan-20261116.md)。

冻结内容哈希：`ea041ea47d120c12923f88086ba7c6b500dc7546e5c8c7cbdfb537a43ec8deea`。

## 扩展依据

[60局新场景筛选](../native-budget-screen-v1-20261116/findings.md)已审计：两组环境与协议均30/30，low调用114→109、输出减少24.4%、未缓存输入减少10.3%，缓存输入也下降。固定low保持不变；GEPA、路由器、前提验证和其他恢复机制均不加入本轮。

## 冻结内容

- [protocol.json](protocol.json)绑定200个计划位置、顺序、原生实现、执行与审计源文件、开发证据及种子核查。
- 10任务 × seeds860020–860029 × high/low，共200局；各任务high先5次、low先5次，场景块打乱后串行。
- [种子核查摘要](seed-exposure-summary.json)：127,633份保留结构化元数据，包含忽略及隐藏文件，无匹配和解析错误。它不证明删除历史或其他机器没有用过这些seed。
- 同一原生在线入口、提示、接口、40次调用、900秒原生预算和finish协议；只改变推理等级。每局重新生成代码，不回放源程序。
- 原生入口与计时包装器直接复用已验证版本；本阶段包装器只有阶段校验不同。新增检查验证矩阵平衡、种子分离和统计边界，没有额外付费预检。
- 无自动重采、替换或客户端重试；服务/宿主故障保留并停止。代理内部重试与真实账单仍不可见。

## 预定判定

要求相对配对high无新增环境或协议失败，输出至少减少10%，调用与总输入不增加，三个已报告计费桶全部已知且均不增加并至少一项下降。采用标准比30场景筛选更严格，执行前固定。

报告环境与协议两种配对得失及保守95%区间；逐任务分层展示。100对零新增失败仍不能证明真实损失不超过1个百分点，不预设正式非劣结论。三项计费用量、实际协议/进程时间和物理完成时间分别保留；ActiveTrack单列。失败目标任务按预定900秒惩罚，原始时间同时报告。

本轮使用全新场景并冻结固定设置，定位为最终覆盖确认；它不自动证明通用算法贡献。结果出来后再决定跨环境研究，不提前训练路由器。

## 执行与审计

协议必须先推送，再执行以下第一条命令。输出使用新目录：

```text
python scripts/run_with_local_proxy.py repro.budget_confirmation.study run --freeze results/native-budget-confirmation-v1-20261116/protocol.json --out runs/native-budget-confirmation-v1-20261116
python scripts/audit_budget_confirmation.py --freeze results/native-budget-confirmation-v1-20261116/protocol.json --run runs/native-budget-confirmation-v1-20261116 --out results/native-budget-confirmation-v1-20261116/audit.json
python scripts/render_budget_confirmation_report.py --audit results/native-budget-confirmation-v1-20261116/audit.json --out results/native-budget-confirmation-v1-20261116/findings.md
```

完整审计需要200次尝试全部留存并与冻结矩阵一致；中断记录不得包装成完整比较。
