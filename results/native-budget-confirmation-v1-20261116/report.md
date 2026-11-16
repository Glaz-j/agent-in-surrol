# 固定high/low：100场景配对确认

2026-11-16。200局配对执行已全部完成并通过审计。协议先随提交`39a6365410`推送再启动，设置未按确认结果调整。完整结果见[findings.md](findings.md)，逐局审计见[audit.json](audit.json)，原设计见[确认计划](../../docs/native-budget-confirmation-plan-20261116.md)。

冻结内容哈希：`ea041ea47d120c12923f88086ba7c6b500dc7546e5c8c7cbdfb537a43ec8deea`。

## 正式结果与采用决定

| 指标 | 原生high | 固定low |
|---|---:|---:|
| 环境成功 | 99/100 | 100/100 |
| 协议完成 | 100/100 | 100/100 |
| 模型调用 | 397 | 361 |
| 未缓存输入tokens | 1,629,648 | 1,572,142 |
| 缓存输入tokens | 3,093,632 | 2,629,632 |
| 输出tokens，含推理 | 34,811 | 25,700 |
| 协议返回时间合计，秒 | 2,742.02 | 2,306.96 |
| 协议返回时间中位数 / P90，秒 | 22.30 / 52.03 | 20.71 / 43.96 |

固定low通过三项预登记采用条件：无新增环境或协议失败，输出减少26.2%且调用和总输入不增加，三个计费桶均下降。调用减少9.1%，未缓存输入减少3.5%，缓存输入减少15.0%；本轮协议时间合计减少15.9%，中位数减少7.1%，P90减少15.5%。这是全部尝试的观察结果，不能把差异全部归为内部推理，也不把报告token费用等同于完整上游账单。

审计核验200次尝试、758次模型请求、6,512个封存文件及100对初始场景/观察/原生提示。没有自动替换、客户端重采或服务/宿主故障；原生high唯一失败仍完整计入。原生循环、提示、工具、40次调用和900秒限制、finish协议都保留，每局重新在线生成程序。

采用固定low作为当前正常SurRoL配置的效率选项和后续强对照。原生high保留为完整在线基线；不修改已冻结实现、不开启GEPA融合或训练路由器。成功率差为+1个百分点，预定保守95%区间为[-4.27,+6.21]个百分点，未证明可靠性优越或正式非劣。通用算法贡献仍需超出固定设置的机制和跨环境证据。

## 唯一环境失败及配对轨迹

`PegTransfer_s860026_native_high`在48/50动作步后以`finish(status=failure)`正常结束，调用模型6次；同场景low在第40步成功，调用4次。两组的finish协议均完成，因此环境成功与协议完成分开报告。

high的公开工具反馈显示：首次下降后`reached=True`而`angle_reached=False`，随后闭爪、抬升；第32步未持物。重试接近与闭爪后第39步仍未持物，第41步抬升后`holding=True`，运输后的第48步变为`holding=False`且任务未成功。模型在剩余2步时报告失败。服务、宿主和工具均未报错。

两份在线程序的姿态选择、运动参数和执行序列有差异；单个配对不能隔离这些差异的作用，也不能证明少推理导致成功或增加前提检查就能恢复。该例是确认结果的事后描述，不用于在同一确认集上重新调参。

全部终点不一致场景的原始公开反馈、生成工具参数、最终状态及对应哈希保存在[discordances.json](discordances.json)。该文件重新核验封存记录后提取，未调用模型或重放环境。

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

本轮使用全新场景并冻结固定设置，定位为最终覆盖确认；结果支持固定low的效率配置，但不自动证明通用算法贡献。后续先做跨环境接入核查，不因本轮结果直接训练路由器。

## 执行与审计

本次先推送协议，再按以下顺序执行。复现时应另用新输出路径，避免覆盖封存证据：

```text
python scripts/run_with_local_proxy.py repro.budget_confirmation.study run --freeze results/native-budget-confirmation-v1-20261116/protocol.json --out runs/native-budget-confirmation-v1-20261116
python scripts/audit_budget_confirmation.py --freeze results/native-budget-confirmation-v1-20261116/protocol.json --run runs/native-budget-confirmation-v1-20261116 --out results/native-budget-confirmation-v1-20261116/audit.json
python scripts/render_budget_confirmation_report.py --audit results/native-budget-confirmation-v1-20261116/audit.json --out results/native-budget-confirmation-v1-20261116/findings.md
python scripts/extract_budget_confirmation_discordances.py --out results/native-budget-confirmation-v1-20261116/discordances.json
```

完整审计需要200次尝试全部留存并与冻结矩阵一致；中断记录不得包装成完整比较。
