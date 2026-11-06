# Astra 程序修复 v3：完整开发集结果

2026-11-07。30 次候选生成、420 个搜索条目和 720 个最终比较条目全部闭合；两套独立归档核查一致，没有缺失、未知费用或评估超时。**A1 从原程序的 114/120 提升至 119/120，修复 5 个原始失败，没有新增退化。** 这是三个任务、一次搜索重复、已知开发场景上的可行性结果。

| 条件 | 方法 | BiPegTransfer | NeedleRegrasp | PegTransfer | 总计 | 修复 / 新增退化 | 生成 tokens |
|---|---|---:|---:|---:|---:|---:|---:|
| B0 | 固定原程序 | 39/40 | 40/40 | 35/40 | 114/120 | — | 源成本另列 |
| B2 | 无执行反馈，从 P0 独立重写 | 39/40 | 40/40 | 38/40 | 117/120 | 3 / 0 | 88,531 |
| B3 | 摘要反馈、固定选例 | 39/40 | 40/40 | 39/40 | 118/120 | 4 / 0 | 89,327 |
| B4 | 丰富 trace、固定选例 | 39/40 | 40/40 | 37/40 | 116/120 | 3 / 1 | 106,777 |
| C1 | 丰富 trace、随机 probes | 39/40 | 40/40 | 37/40 | 116/120 | 3 / 1 | 111,169 |
| A1 | 丰富 trace、失败类型与初态几何覆盖选例 | 39/40 | 40/40 | 40/40 | 119/120 | 5 / 0 | 111,712 |

每种改写方法均生成 6 个候选（3 任务 × 2 轮）；表中费用包含被拒候选。所有方法的源 seed 0 三场均为 3/3，其余 117 个开发场景的成功数按 B0/B2/B3/B4/C1/A1 顺序为 111/114/115/113/113/116。各任务分母相同，汇总率也等于任务宏平均；不是 120 个独立任务。

![完整结果、配对修复与生成成本](figures/repair-development.png)

## 逐场景变化

相对同初态 B0，B2 修复 PegTransfer seeds **1、12、19**；B3 额外修复 **17**；B4/C1 同样修复 1、12、19，但把原本成功的 **16** 变成失败。A1 修复全部五个原始 PegTransfer 失败 **1、12、17、19、27**，并保留其余成功场景。A1 唯一剩余失败是 BiPegTransfer seed 4。

五个最终 PegTransfer 程序均为首轮接纳版本；第二轮没有新晋级。BiPegTransfer 和 NeedleRegrasp 的所有方法仍采用原 P0。各方法 40-case 得分由实际后端判据得出，不能由七例 gate、模型 `finish(success)` 或程序中的自述代替。[独立配对清单](paired-deltas.json)保留 case ID、初态和全部修复/退化关系。

![PegTransfer 的全部 40 个开发场景](figures/pegtransfer-all-cases.png)

## 预先规定的后续判定

[冻结 v3 协议第 8 节](../../../docs/repair-development-protocol-v3.md)把“A1 比 C1、B4 各至少多 2 个净开发成功，且相对 B0 没有新增成功→失败”列为扩大开发复核的信号。本次差值均为 **+3**，新增退化 **0**，预算和证据完整，因此**满足该可行性信号**。

这不是统计显著性检验，也没有验证未见场景。A1 仅比最强的摘要基线 B3 多一个成功，并多用 22,385 生成 tokens；一次生成搜索无法说明优势稳定。选择同时改变了反馈内容与接纳证据，所以这里比较的是整个流程，不能单独归因于几何距离、失败签名或 regression gate。后续须另行冻结多次搜索重复、全任务覆盖、归因消融和独立评估角色，不能修改这批候选或将已见 0–39 重新称为 test。

已有 PyRUA-RSI、RoboRSI、ASPIRE/COAP 等直接先例，见[新颖性审查](../../../docs/repair-novelty-audit-20261107.md)。当前正结果支持继续检验这个组合，不足以把组合本身称为新的算法或 A 会论文贡献。共同 API、派生抓放点、专家知识和控制原语仍保留，不能称“无专家”或纯视觉控制。

## 完整费用和复用

30 次真实生成 HTTP 尝试的 provider 用量为 **428,973 input + 78,543 output = 507,516 total tokens**。其中 cached input 66,816、reasoning output 25,645 分别是上述输入/输出的子集，不能再相加。30/30 请求的必需及可选明细均有记录，没有未知费用；美元费用未核验。请求和响应声明的模型均为 `gpt-6-astra`，该字符串不是供应商内部引擎的独立证明。

| 原始物理执行归属 | 次数 | 环境步数 |
|---|---:|---:|
| 原始 bootstrap | 120 | 4,167 |
| 本轮新增搜索评估 | 223 | 7,366 |
| 本轮新增最终评估 | 152 | 5,318 |
| 去重合计 | 495 | 16,851 |

完整账本是 **120 bootstrap + 420 search + 720 final = 1,260 logical slots**；其中 885 个条目复用已有记录，包含对先前已完成的 120 次 bootstrap 的引用，其余 375 条首次触发本轮新增物理执行。累计物理证据为原始 120 + 新增 375 = 495 份。缓存绑定完整程序、任务/场景、环境、观测与初态，复用保留原始归属和失败。另有事前确认的 3 次失败复跑、142 步，单列在这 1,260 个条目之外。[独立分相费用](cost-phase-breakdown.json)与严格报告一致。

评估使用冻结的内存回放 transport，新增 LLM/API 请求为 0；证据是绑定实现与一致的原生 dispatch/执行日志，并非独立网络抓包。原始十任务源程序生成的 **440,253 tokens** 只计一次；它是完整 paired pilot 成本的子集，不能与该 pilot 再相加。技术中止 v2 的 **55,530 tokens** 也保留为额外开发成本，不计入 v3 的 507,516。这些分项不是整个历史项目的总费用。

## 可复算证据

- 完整原始提交：[`365d61220e48606afc9cb530fba36d9fc4d8c365`](https://github.com/Glaz-j/pyrua-surrol/commit/365d61220e48606afc9cb530fba36d9fc4d8c365)。Git archive SHA256 `5f4398d7afb6a545634c69134fe9f9c941c6f8bb2d75497e775eb6c9035dc18f`。
- [严格报告](report.json)由该归档自己的 reporter/auditor 生成；[归档记录](archive-verification.json)和[驱动源码](archive_audit.py)明确把全部外部读取限制在归档内。结果 `complete_valid=true`，错误为 0。
- [第二套独立核查](independent-check.json)及[源码](check_archive.py)不导入执行器或原审计模块；重新计算 720 个最终场景、30 次原始响应费用、父链/gate、1,260 条缓存引用和物理费用。首次全量运行通过，[执行记录](independent-check-receipt.json)保留。
- [根进程退出观察](process-observation.json)记录原运行 exit 0；这是操作者派生记录，不冒充独立时间戳证明。每个原始操作另有自身执行 receipt。
- [搜索阶段处理量诊断](search-diagnostic/diagnostic.md)只使用此前 30 槽搜索归档：B3/B4 的选例相同，但第二轮 incumbent 可不同；几何特征没有缺失不代表距离有效。[候选结构审查](candidate-structure.md)在读取最终成绩前完成，不能用静态代码区别证明效果因果。
- [绘图源码](make_figures.py)核对两份完整报告及配对初态后生成 [PNG/SVG 和数值](figures/README.md)。没有新模型请求或仿真用于归档、核查或绘图。

阶段历史保留：[前三槽](../checkpoint-03/report.md)、[首轮 15 槽](../checkpoint-15/report.md)、[完整 30 槽搜索](../checkpoint-30-search/report.md)。这些早期报告中的“最终得分未知”描述当时状态，不再代表本终局。

### 重新核查

归档驱动拒绝覆盖已有输出；在新的、停留于原始证据提交的 checkout 中运行。`ORIGINAL_CHECKOUT` 指包含本报告及审计驱动的当前 checkout，`NEW_CHECKOUT` 必须是新的目录。以下仅为复算命令，不会调用模型或模拟器：

```text
git worktree add --detach NEW_CHECKOUT 365d61220e48606afc9cb530fba36d9fc4d8c365
mkdir NEW_CHECKOUT/_internal
python -B ORIGINAL_CHECKOUT/results/repair-development-v3-20261107/final/archive_audit.py --repo-root NEW_CHECKOUT --revision 365d61220e48606afc9cb530fba36d9fc4d8c365
python -B ORIGINAL_CHECKOUT/results/repair-development-v3-20261107/final/check_archive.py --archive-root NEW_CHECKOUT/_internal/archive-365d612-repair-v3-final --suite-relative runs/repair-development-v3-20261107 --complete-report NEW_CHECKOUT/results/repair-development-v3-20261107/final/report.json --expected-manifest-sha256 3b68cabe1553b8d984c25bab3154f2d345f1765425188bf9ec1b56eaa0cc45f5 --out NEW_CHECKOUT/_internal/independent-check.json
```

完整归档驱动需要 Python 3.12+ 标准库和 Git（本次使用 3.12.7）；若路径含空格请按所用 shell 加引号。严格报告和独立报告的 JSON 排版/换行可能因运行环境不同，比较时应核对结构与各原始证据 SHA，而不是假定每次输出字节都相同。绘图另需 Matplotlib。`index.json` 列出本报告包的字节身份，不包含自身。
