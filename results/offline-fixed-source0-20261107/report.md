# 固定代码回放：源场景一致性检查

2026-11-07。固定上一轮 Astra pilot 中全部 10 个任务的 cells/seed-0 响应序列，经未改动的原生 PyRUA 解析器执行。
**10/10 成功；初态、图像与完整 ActiveTrack 轨迹一致，全部 primitive ledger 在仅移除 started_at/elapsed_s 后逐条相等。**

- [独立结果审计](report.json)与[源运行逐项比较](source-comparison.json)。
- [冻结源程序 bundle](../offline-source-20261107/fixed-cells-seed0.json)；[原始回放记录](../../runs/offline-fixed-source0-20261107)。
- 执行代码 commit：`b608779`；原始在线 pilot 的执行代码为 `eb80450`。

| 指标 | 结果 |
|---|---:|
| 目标任务成功 | 9/9 |
| ActiveTrack 完整 500 步存活 | 1/1 |
| 新模型调用 / 新模型 tokens / HTTP 请求 | 0 / 0 / 0 |
| 内存中已记录响应派发 | 37 |
| 来源 cells 的生成成本 | 37 次模型回复，440,253 tokens |
| 整个源 pilot 的两接口总成本 | 108 次回复，1,294,041 tokens |

来源 cells 成本是整个 pilot 的子集，两项不能相加；此处均不含更早实验及独立 schema 预检。回放仍需仿真与计算，不是整个方法“零成本”。
当前 ActiveTrack 记录的完整 horizon 平均误差为 1.658 px，最大 96.037 px（包含初始误差），与原运行一致。

这验证回放实现，没有检验未知场景泛化，也不是 RSI 改进。源代码中的状态查询仍可读取新场景，但后续 assistant 响应被固定，不能因新反馈重新规划；源 finish 文本也可能过时，得分只取当前环境判据。
offline 的 120 秒墙钟预算与原在线预算独立，不复现模型服务延迟。

另一个预声明的 90 局计划覆盖每任务 seeds 1–9，单列为 other_development_seed。其结果不得通过替换源代码、挑选成功 seed 或删除失败来改善。
本次离线运行以 nice 10 执行，与在线对照有时间重叠，墙钟时间仅作诊断，不作为硬件归一化的速度比较。

复核：

```bash
python -m repro.offline.report --suite runs/offline-fixed-source0-20261107 \
  --out results/offline-fixed-source0-20261107/report.json
```
