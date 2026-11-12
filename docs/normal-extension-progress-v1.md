# Balanced normal coverage extension

The user requested ten tasks times ten initial scenes as the uniform main
benchmark, with perturbations as a separate layer. The
[supplemental protocol](normal-extension-protocol-v1.md), validated entry point,
analysis and complete 700-case manifest were published at `2069d4ec2` before
the first additional episode.

## Coverage

| Component | Existing | Added | Final normal coverage |
|---|---:|---:|---:|
| Source 0, each offline arm | 100 | 0 | 100 |
| Source 1, each offline arm | 30 | 70 | 100 |
| Source 2, each offline arm | 30 | 70 | 100 |
| Native online shared reference | 100 | 0 | 100 |

Five offline arms are retained, so the extension adds 700 physical attempts.
The completed balanced comparison contains 1,500 offline attempts plus 100 unique
native-online attempts. Original stress results remain separate. This is a
post-analysis coverage extension, not a newly blinded test: the same scenes
were already evaluated for source zero. The algorithms and original protocol
remain unchanged.

## Historical first checkpoint

At the first checkpoint the dispatcher was running. [Checkpoint 01](../results/normal-extension-v1-20261112/checkpoint01-audit.json)
audits 28 completed original attempts, with no semantic audit errors or provider
calls. This is a partial coverage snapshot, not a final score or method ranking.
The remaining slots were still running at that snapshot. All original records
and this checkpoint remain unchanged; the final result below supersedes its status.

Eight entry-point/matrix/runtime checks passed before dispatch. New episodes
invoke the unchanged original runtime through the separately frozen extension
entry point. The original 1,584-case manifest still passes its coverage test.

## Commands used for the completed final analysis

```bash
python scripts/report_normal_extension.py runs/normal-extension-v1-20261112 --out results/normal-extension-v1-20261112/final-audit.json
python scripts/compare_normal_extension.py runs/normal-extension-v1-20261112 --audit results/normal-extension-v1-20261112/final-audit.json --out results/normal-extension-v1-20261112/balanced-normal-final.json --markdown results/normal-extension-v1-20261112/report.md
```

The comparison rejects incomplete coverage, verifies all original and added
result hashes and matched initial states, and requires exactly ten tasks times
ten scenes for every source/arm. It reports per-task completion, supplemental
paired tests, conditional PSM efficiency, and the additional physical resources.
All output paths are exclusive: use fresh paths for rechecks. No new model calls
are requested by the extension or its reporting tools.

## 完整结果：每组统一 100 场

700 场新增执行全部结束，最终审计 700/700，无缺失、无审计错误、无服务故障。
合并时验证了原始和新增结果的哈希、初始状态一致性以及每组十任务各十场的覆盖。
结果包含 1,500 场离线正常执行和 100 场共享的原生在线参考，合计 1,600 个不重复的正常尝试。

| 程序来源 | 原程序 | 提速 | 恢复 | 提速＋恢复 | 提速＋简单标志 |
|---|---:|---:|---:|---:|---:|
| 0 | 97/100 | 98/100 | 100/100 | 98/100 | 98/100 |
| 1 | 93/100 | 91/100 | 98/100 | 95/100 | 95/100 |
| 2 | 87/100 | 95/100 | 96/100 | 95/100 | 95/100 |

原生在线参考为同一批 99/100，跨程序来源展示时不重复计作三批执行。
三个来源的融合与简单标志在正常条件下逐场结果完全相同。恢复单独的总完成率
分别为 100%、98%、96%，均高于融合的 98%、95%、95%。融合相对恢复在
58、55、57 个共同成功的 PSM 场景上，任务等权步数减少 11.88%、11.77%、13.83%。
十二项补充成功率比较均未通过各来源四项检验的 Holm 校正，不把观察到的差值
自动称为显著改善。

完整覆盖还暴露了来源差异：来源 2 的 MisOrient 为所有离线方法共同的 7/10，
因为相机程序保持不变；GauzeRetrieve 在各来源的原程序/恢复中为 10/10，
提速组合为 8/10。这些失败原样保留，不用测试结果修改算法再覆盖原尝试。

新增部分消耗 49,193 个环境步、6,706 次公共状态查询、49 次局部续执行，
模型请求和 tokens 均为零。原研究 3,343 次物理执行加上本次 700 次为 4,043 次，
此前三十次源程序构建仍单独计数；已知 tokens 总量仍为 13,110,464，三次历史
未知用量保持未知。

[最终语义审计](../results/normal-extension-v1-20261112/final-audit.json) ·
[完整结果与逐任务表](../results/normal-extension-v1-20261112/report.md) ·
[机器可读配对分析](../results/normal-extension-v1-20261112/balanced-normal-final.json)

后续[全任务扰动设计](all-task-stress-design-v1.md)仍是未执行草案：先校准可行性，
再固定各任务适用的动作通道与扰动窗口，每个正式条件单列 100 场结果。
原三任务 36 场扰动结果保持其原来的范围。

## 论文发布整合

第五版预印本已纳入统一 100 场主表、三十行逐任务结果、配对成功率与动作消耗分析，
共 26 页、24 条参考文献。PDF 已逐页检查，编译无越界或未解析引用；发布清单
同时绑定原确认结果和 700 场扩展的审计、分析及正文哈希。
见[论文 PDF](../paper/main.pdf)和[构建说明](../paper/README.md)。
