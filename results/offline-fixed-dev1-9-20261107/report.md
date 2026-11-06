# 固定代码回放：90 个开发场景

2026-11-07。全部 10 个任务的 Astra cells/seed-0 响应序列保持固定，在每任务 seeds 1–9 上执行。
**90/90 记录通过独立审计，88/90 环境成功；2 个策略失败，0 个基础设施错误或超时。**
这属于开发集固定程序基线，不是 RSI 改进，也不是最终未见测试集。

- [独立审计 JSON](report.json)；[90 局原始记录](../../runs/offline-fixed-dev1-9-20261107)。
- [冻结源 bundle](../offline-source-20261107/fixed-cells-seed0.json)，SHA256 `2b2661b7cb750cfd1d7b82ab6d4084c9b3f67d1c0cf291ff002aafedb06811e8`。
- 预先提交的 manifest：`5164daf58142d5bba83f1567a177b20be8e7e96e00039cf4dcfb05d70158f963`；执行代码 `b608779`，计划提交 `e9e9b5d`。
- [源场景一致性检查](../offline-fixed-source0-20261107/report.md)另报 10/10，不计入这里的 90 局。

| 任务 | 成功 / 计划 | 环境步数 |
|---|---:|---:|
| ActiveTrack | 9/9 | 4500 |
| BiPegTransfer | 8/9 | 333 |
| ECMReach | 9/9 | 64 |
| GauzeRetrieve | 9/9 | 320 |
| MisOrient | 9/9 | 99 |
| NeedlePick | 9/9 | 294 |
| NeedleReach | 9/9 | 54 |
| NeedleRegrasp | 9/9 | 260 |
| PegTransfer | 8/9 | 363 |
| StaticTrack | 9/9 | 112 |

目标任务为 **79/81**；ActiveTrack 为 **9/9 完整 500 步存活**，不能把存活率解释成新的低层跟踪控制器贡献。
ActiveTrack 逐局完整 horizon 的误差、覆盖范围及采样限制见 JSON；没有把未记录的采样数当成已知。

这 90 局新增模型调用、模型 tokens 与 HTTP 请求均为 **0**；原生 runtime 的 **333 次**计数是内存中派发已记录响应。
环境仍实际执行了 **6,399 步**。来源 cells 的生成成本为 37 次回复、440,253 tokens；整个双接口源 pilot 为 108 次回复、1,294,041 tokens，前者是后者子集，两者不能相加，也不按回放局数重复计费。
零 API 的证据来自冻结的内存执行实现与互相一致的日志，没有独立抓包证明。运行与在线实验有时间重叠，墙钟不作归一化速度比较。

## 两个失败

**PegTransfer seed 1，49/50 步。** 公开 state 在 step 34 显示已持物；运输使用固定 9 步，到 step 43 返回 `reached=False`、残差 0.09203 world units，代码仍释放 6 步，最终失败。
目标来自当局 live `place_point`，不能归因为直接抄写源坐标。证据：[公开 ledger](../../runs/offline-fixed-dev1-9-20261107/PegTransfer_s1/calls.jsonl)、[当前判分](../../runs/offline-fixed-dev1-9-20261107/PegTransfer_s1/result.json)。

**BiPegTransfer seed 4，44/50 步。** 初次 lift 的 tip 到位，但 step 18 公开 state 仍为 `holding=False`，物体高度未变；固定程序随后继续运输、交接和释放。
后续两个接近动作也返回未到位。可确认首次抓持未实现及缺少阶段条件检查；本次公开记录不能确定接触或物理原因。
证据：[公开 ledger](../../runs/offline-fixed-dev1-9-20261107/BiPegTransfer_s4/calls.jsonl)、[当前判分](../../runs/offline-fixed-dev1-9-20261107/BiPegTransfer_s4/result.json)。

两局最后都重放了源程序的成功摘要，但评分始终取当前环境判据，正确计为失败。增加 guard 是否足够、能否在相同 50 步内恢复，都尚未验证。

## 接下来的开发检查

BiPegTransfer、NeedleRegrasp、PegTransfer 在 seeds 0–9 合计 28/30 成功，仅有 2 个失败。
按照[开发扩展计划](../../docs/code-repair-development-plan-20261107.md)，先冻结这三个任务的 seeds 10–39 共 90 局，保持同一源代码与评价条件；不生成修复候选，不接触 validation/test。
初始任务选择发生在已知开发结果之后，包含两个双臂任务和一个单臂搬运对照，不能声称任务选择独立于开发信息。

复核命令：

```bash
python -m repro.offline.report --suite runs/offline-fixed-dev1-9-20261107 \
  --out results/offline-fixed-dev1-9-20261107/report.json
```
