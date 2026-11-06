# 程序修复之前：开发场景扩展

2026-11-07。当前[固定程序开发基线](../results/offline-fixed-dev1-9-20261107/report.md)在 seeds 1–9 为 88/90，两个失败均保留。
BiPegTransfer、NeedleRegrasp、PegTransfer 加上各自源场景 seed 0 后为 28/30，只有 2 个失败场景。此时尚未生成优化候选。

先检查是否有足够、可重复的改进空间，再运行优化器。新的不可变计划为：

| 项目 | 固定值 |
|---|---|
| 任务顺序 | BiPegTransfer、NeedleRegrasp、PegTransfer |
| 开发场景 | 每任务 seeds 10–39，90 局，按任务和 seed 串行 |
| 源程序 | 全部 10-task cells/seed-0 bundle 原封保留；本计划选上述三个任务执行 |
| bundle SHA256 | `2b2661b7cb750cfd1d7b82ab6d4084c9b3f67d1c0cf291ff002aafedb06811e8` |
| manifest SHA256 | `e40cf872247b07002cefd30d990746ad4b6a12425d4c234c63fdf01c899df53a` |
| 运行目录 | `runs/offline-headroom-dev10-39-20261107` |
| 条件 | 同一原生 PyRUA runtime、Robot 原语/知识、50 步环境预算、120 秒离线预算及 30 秒外层宽限 |
| 模型/API | 只内存回放，无新模型请求或候选生成 |
| 错误处理 | 保留全部计划分母与首次终态，不覆盖或自动重跑失败；未知进程阻止后续执行 |

本计划在运行上述新场景之前提交；任务选择已知前面的开发结果，包含两个双臂交接任务和单臂搬运对照，不声称与开发数据无关。0–39 在旧项目中用于专家/控制器开发，全部继续标为 development。这里仅扩展代码修复的开发 bank，不把已有场景重新称为未见测试集。

若三任务 seeds 0–39 的 120 局合计仍少于 3 个失败场景，则不启动当前修复比较。若至少有 3 个失败，先按任务顺序、seed 升序选首 3 个失败，各额外重复一次确认初态和公开判分；这最多 3 局单独登记，不隐藏为免费探索。不能稳定复现的场景不冒充稳定反例，所有结果仍保留。

只有至少 3 个稳定失败且审计有效，才冻结并启动新的优化实验。优化方向比较等预算独立重试、文本反馈修复、结构 trace 修复、随机选测试和反例选测试；使用共同回归验收规则。候选 schema、全部提示词、反馈裁剪、测试选择、预算与停止规则须在生成候选前冻结到独立 manifest。

上述条件检查不证明一定能修复这些失败，也不保证研究新颖性。若基线接近天花板或缺乏可重复反例，将如实报告，另立明确的扰动协议；不改原成功阈值、原语或隐藏增加测试难度。

[历史使用审计](seed-provenance-audit-20261107.md)确认旧文档记载 NeedleRegrasp 专家开发覆盖 seeds 0–59；旧 BC/HER 示范也可能覆盖到 99。因此早期草案中的 validation 40–79 提案已撤回，不能将它称为未接触数据。最终 test 1000–1099 也仍是待冻结提案，本计划没有执行这些场景。validation 和最终 test 将另行冻结，不因没有找到本地日志就断言从未使用。

```bash
python -m repro.offline.suite \
  --bundle results/offline-source-20261107/fixed-cells-seed0.json \
  --out runs/offline-headroom-dev10-39-20261107 \
  --tasks BiPegTransfer NeedleRegrasp PegTransfer --seeds 10-39 --run --resume
```
