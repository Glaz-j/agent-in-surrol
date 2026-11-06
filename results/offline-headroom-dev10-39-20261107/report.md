# 固定代码：三个任务的开发扩展

2026-11-07。按照[已提交的开发计划](../../docs/code-repair-development-plan-20261107.md)，对三个任务各执行 seeds 10–39，共 90 局。
**90/90 记录通过独立审计，86/90 环境成功；4 个策略失败，0 个超时或基础设施错误。**
原始源策略、评价器、原语、观测与 50-step 总预算均保持固定，没有生成新策略。

- [独立审计](report.json)；[原始 90 局](../../runs/offline-headroom-dev10-39-20261107)。
- manifest：`e40cf872247b07002cefd30d990746ad4b6a12425d4c234c63fdf01c899df53a`，计划已在 `f80b8f5` 提交；源执行实现为 `b608779`。
- bundle：`2b2661b7cb750cfd1d7b82ab6d4084c9b3f67d1c0cf291ff002aafedb06811e8`。
- [合并的三任务开发 bank](development-bank.json)把 source-0、seeds 1–9、seeds 10–39 的已审计记录按 case 唯一合并，共 120 局。

| 任务 | 本次 seeds 10–39 | 全部 seeds 0–39 | 失败 seeds |
|---|---:|---:|---|
| BiPegTransfer | 30/30 | 39/40 | 4 |
| NeedleRegrasp | 30/30 | 40/40 | 无 |
| PegTransfer | 26/30 | 35/40 | 1, 12, 17, 19, 27 |

三任务合计 **114/120**。这里全部是开发数据；源场景 seed 0 仍标为已见，任务选择也已知早期开发反例。不能将此数字称为优化后的性能或未见测试集泛化。

本次新增模型调用、模型 tokens 与 HTTP 请求均为 **0**，内存响应派发 **540** 次，实际执行 **3,104** 个环境步。
来源模型生成成本只属于共同 bundle，不在三个报告之间重复相加；此处零 API 不表示仿真无成本。运行与在线对照有时间重叠，墙钟不作归一化速度比较。

新增四个失败均为 PegTransfer：seed 12/19 用了49步，seed17/27用了43步，native status均为completed、当前环境判分为false。
公开反馈表明 seed12/19 与旧 seed1 相似：已持物，但固定9步运输返回未到位后仍松爪。
seed17/27在lift后仍未持物，之后运输本身到位，属于另一类失败。这里只描述执行证据，不把异常夹爪读数直接归因于特定接触/物理问题。

按事前规则，接下来对按任务顺序和 seed 升序的前三个失败 **BiPegTransfer/4、PegTransfer/1、PegTransfer/12** 各额外重复一次。
单独的[确认计划](../../runs/offline-failure-confirmation-20261107/confirmation-plan.json)在重复之前提交；不替换原始失败，不把重复纳入上表，不因结果不利另挑场景。
只有确认至少三个稳定失败后，才按另行冻结的生成/选择/验收协议运行优化器。当前还没有 RSI 提升结果。

```bash
python -m repro.offline.report --suite runs/offline-headroom-dev10-39-20261107 \
  --out results/offline-headroom-dev10-39-20261107/report.json
```
