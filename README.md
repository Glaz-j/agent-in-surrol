# PyRUA-SurRoL

**Efficient and reusable robot programs across all ten SurRoL tasks.**

把 PyRUA-Lean 的交互式代码控制接入 SurRoL，覆盖单臂、双臂、相机运动和目标跟踪，并提供接口对照、固定程序回放、程序修复与完整审计证据。

## Paper

**[Beyond Success Rates: Efficient and Reusable Robot Programs in SurRoL](paper/main.pdf)**

**Zhaoye Wu（吴昭烨） · School of Informatics, Xiamen University（厦门大学信息学院）**

[PDF](paper/main.pdf) · [LaTeX / build instructions](paper/README.md) · [Evidence map](paper/research-evidence.json) · [Citation](CITATION.cff)

2026-11-12 第五版预印本，共 26 页，已整合统一 100 场正常评测。采用 ICLR 2027 官方格式，署名吴昭烨、厦门大学信息学院。此前阶段保留在[阶段归档说明](docs/phase-closeout-20261110.md)。

2026-11-12 效率与恢复研究已完成十项机制的首轮筛选，以及 240 次跨任务/程序来源配对和 90 次恢复程序比较。**1,584 次独立确认已全部完成，最终审计无缺失、无新增错误。** [完整配对结果](results/efficiency-recovery-20261112/confirmation-main-report.md)已发布。 见[十项方案、开发结果与当前进展](docs/efficiency-recovery-progress-20261112.md)、[完整研究协议](docs/efficiency-recovery-protocol-v1.md)和[独立确认协议](docs/independent-confirmation-protocol-v1.md)。当前 PDF 已整合开发筛选、独立结果、完整对照、24 条引文与成本分析。

2026-11-12 统一覆盖补测已完成：每批源程序、每种离线方法均为 **10 个任务 × 10 个初始场景＝100 场**。新增 700 场全部通过最终审计，无新增模型请求。见[完整正常评测](results/normal-extension-v1-20261112/report.md)及[协议与过程](docs/normal-extension-progress-v1.md)。这是原结果发布后的覆盖扩展，原冻结结果保留。

2026-11-12 新一轮恢复研究：已完成 54 场开发试验和单列的 18 场已知失败诊断。效果检查与有界重抓在一个 GauzeRetrieve 失败场景中完成了实际修复；完整对照、额外开销和下一版算法见[恢复研究进展](docs/effect-recovery-progress-v1.md)。这些小样本不替代下方完整 benchmark，也尚未并入第五版论文。

2026-11-12 多个生成 seed 的小样本验证已完成：三个源程序组各九场，新提速恢复与旧提速恢复均为 9/9，动作步数相同，但新方法增加状态查询。新增 108 场全部审计通过；因尚未显示新增收益，按预定条件不启动完整 benchmark。见[三来源筛选结果](docs/effect-source-progress-v1.md)。

2026-11-12 随后根据用户明确要求，完成新恢复方法的 **900 场完整正常评测**，全部通过最终审计。三组源程序的效果恢复＋提速分别为 **100/100、97/100、97/100**，原融合分别为 98/100、95/100、95/100。六次重抓全部重新持物并最终成功，收益集中于两种 GauzeRetrieve 场景；相对原恢复，共同成功机械臂场景的任务平均动作步数减少 10.5%–12.6%，状态查询增加约 26%–28%。本轮零新增模型调用，复用旧基线后共比较 2,500 个不重复尝试。见[完整结果与逐次恢复](results/effect-benchmark-v1-20261112/final/report.md)、[最终审计](results/effect-benchmark-v1-20261112/final-audit.json)和[分析与采用决策](docs/effect-benchmark-progress-v1.md)。算法未重调，此前小样本筛选结论仍保留；本批使用已暴露正常场景，尚未并入第五版论文，也未新增完整扰动实验。

## Full-task normal benchmark: 100 scenes per source and method

技能采样对照已[完成并通过完整审计](results/skill-probe-coverage-v1-20261113/final-audit.json)：**192 次有效执行，零新增模型调用**。在同样的干预上限下，按适用条件筛选位置使实际触发技能的样本从 4/48 增至 28/36，学习路由由 8/12 提升至 10/12；两次修复均来自已暴露的 BiPegTransfer 正常开发场景。固定配送版本也达到 10/12，学习路由与它相比少用 11 次查询。见[完整成本与配对分析](results/skill-probe-coverage-v1-20261113/final-analysis.md)。改进后的八组 [V4 完整对照协议](docs/skill-group-factorial-progress-v1.md)另行冻结，尚无独立评测优势结论。

方案三的[持续学习 V3 修订协议](docs/skill-group-continual-progress-v1.md)已冻结：三种任务到达顺序、联合／固定边界／单版本三组对照，27 个检查点各评测 160 场。修订修复了编译器错误，并统一固定结构的生成约束；[90 场原生编译验证](results/skill-suite-preflight-v1-20261113/report.md)已通过完整审计。V2 的原始实验继续保留，V3 从空技能库开始，使用同一场景库作配对研究。完整顺序审计和旧／新／未来任务配对分析工具已实现，尚无持续学习效果结论。

方案三的新[技能结构／版本学习实验](docs/skill-group-factorial-progress-v1.md)已启动真实 Astra 搜索，包含原程序、共同初始化、A、B、独立组合、联合学习，以及各自搜索的原子／固定结构对照。每组最终评测为十任务 × 十正常场景，再加两种扰动各 60 场，共 220 场；学习效果尚待完成和审计。前置的 [150 场原生一致性检查](results/skill-groups-preflight-v1-20261113/final-audit.json)已全部通过。另行运行的持续学习实验已有[首两个阶段的完整审计](results/skill-group-continual-v2-20261113/learning-prefix-audit-001.json)：64 次有效执行、2 次模型请求、37,967 token，尚无被接受的技能更新；多个任务顺序和旧任务回归的最终结果仍待完成。

方案二的 [660 场完整程序对照](results/adaptive-monitor-controls-v1-20261112/report.md)已完成并通过最终审计：直接修复 158/220，文字经验与代码检索各 162/220，零新增模型调用。该分母包含 100 场正常、60 场强扰动和 60 场新扰动；自适应监控主实验仍在运行，暂不据此宣称联合方法优势。

技能组合干预的[198 场执行也已审计通过](results/skill-interaction-diagnostic-v1-20261112/final-audit.json)，零新增模型调用。已暴露场景与新场景分开报告；新场景下 40 个组合比较没有正向效用交互，也没有“两个修改一起才成功”的情况。有一个组合使原本单独修复成功的 PegTransfer 场景失败，提示版本兼容性需要学习和验证。见[完整组合与反例分析](results/skill-interaction-diagnostic-v1-20261112/final-analysis-v2.md)；这些配置共享场景，不是 40 个独立统计样本。

新技能表示后的[82 场真实迁移试验已通过审计](results/skill-roles-transfer-v1-20261112/final-audit.json)，一次 Astra 请求消耗 15,974 token。新技能体在六项机械臂任务、24 个场景中实际调用 140 次，解决了此前“没有匹配到技能体”的问题；但原程序和新方案仍同为 30/32，零新增修复、零回归，查询从 148 增至 366。见[覆盖、物理变化与结果分列分析](results/skill-roles-transfer-v1-20261112/final-analysis.md)。接口泛化已经扩大，当前尚无任务完成收益，不将其写成有效的持续学习算法。

方案一完整对照已[审计完成](results/diagnosis-operator-factorial-v1-20261112/final-audit.json)：**1,306 次有效执行、12 次 Astra 请求、271,173 token**。每组十任务各十个正常场景，加六项机械臂任务各十个强扰动场景，共 160 场。原程序、主动诊断、独立组合和联合方法均为 138/160；被动算子进化与单轨迹预测选库均为 142/160，正常场景达到 100/100。四个新增成功都来自另一份 PegTransfer 源程序，七项学习器未见任务没有成功率提升，**本批不支持主动诊断或联合学习的额外收益**。随后完成的[完整程序修复与文本／代码检索对照](results/repair-transfer-controls-v2-20261112/final-analysis.md)分别为 138/160、142/160、142/160；文本经验与算子方法成功结果相同，少用 560 次状态查询。各方法的开发成本单列，未将其描述为全流程等成本对照。

针对技能迁移的匹配障碍，新增公开 API 参数角色表示已完成[90 场原生一致性审计](results/skill-roles-preflight-v1-20261112/final-audit.json)：十任务、三份源程序的动作和最终状态全部保持一致。原程序／接口改写／带观测调度均为 28/30；接口改写不增加查询，带观测调度增加 127 次。新表示把不同表达式和参数写法下的 127 个调用位置归入七类接口；这只证明接口兼容，实际泛化将由[单次 Astra、最多 82 场的条件技能迁移试验](runs/skill-roles-transfer-v1-20261112/manifest.json)检验。

方案三首轮学习现已完成并[通过审计](results/skill-learning-pilot-v1-20261112/final-audit.json)：**272 次有效执行、3 次 Astra 请求、69,527 token**。固定技能版本在选择集由 7/12 提升至 10/12，但新评测的原程序、固定版本和路由选择均为 30/32。逐次[覆盖分析](results/skill-learning-pilot-v1-20261112/final-analysis.json)发现：十份目标程序均未匹配到新技能体，固定版本只是增加 122 次查询，路由则选择退回原程序。因此本批没有技能迁移收益。下一步改进技能抽象，并按[已冻结的组合干预协议](runs/skill-interaction-diagnostic-v1-20261112/manifest.json)检查单技能收益是否遗漏组合效果；完整独立对照与持续学习仍在推进。

新研究进展：三套程序学习方案见[完整工作计划与结果](docs/program-learning-workplan-v1.md)。原生完整 Python 执行器已通过 **40/40 一致性审计**。Astra 已实际生成竞争假设和六个可执行干预，新增 **33 场仿真、3 次模型调用、71,696 token**：三个原始失败均被步数／释放时机干预修复，坐标干预均未修复；24 场新场景对照中，主动与随机选择表现相同，尚未显示主动选择收益。两批均通过审计。修复算子进化、程序/监控共同进化和技能结构学习的完整比较尚未完成，暂未更新论文主张。

随后完成修复算子的两代学习、变异、合并与迁移试验，新增 **52 场仿真、2 次 Astra 调用、44,116 token**，全部通过[最终审计](results/operator-learning-pilot-v1-20261112/final-audit.json)。迁移集原程序为 7/8，首代与进化后的算子均为 8/8；新增修复来自另一份 PegTransfer 源程序。进化使状态查询由 58 降至 50，但仍高于原程序的 40 次。未见任务本来就成功，本批尚无新任务修复收益证据。完整 A/B/联合算法对照与另外两套研究仍在推进。

程序—监控学习的组件试验已完成 **192 场仿真、2 次 Astra 调用、59,154 token**，全部执行通过[最终审计](results/monitor-learning-pilot-v1-20261112/final-audit.json)。独立评测原程序为 6/12，修改动作代码后为 10/12；持续检查、固定阈值、周期检查和学习分配均为 10/12。学习分配未触发检查，与仅修改代码的消融相同，尚无监控额外收益。开发试验还暴露了后期检查点采样缺失；第二轮生成因未明示的候选名称长度限制被拒绝，成本已保留，接口修订另行隔离。详见[完整结果与下一步](docs/program-learning-workplan-v1.md)。三个方案的完整 A/B/联合、迁移和持续学习研究仍未完成。

运行时现已接通“继续、检查、双臂刷新、局部修复、真实 Astra 修复后续执行”五条路径。新增 [67 场集成试验](results/monitor-runtime-v2-20261112/final-audit.json)，实际调用 Astra 3 次、13,888 token；24 次原生执行一致性检查通过。发现并单独修复了提前成功后的终止处理问题，[3 场固定响应复核](results/monitor-runtime-terminal-v1-20261112/final-audit.json)保持物理轨迹完全一致、零新增模型调用。在线子集与配对控制均为 2/3，尚无成功率增益；这批用于验证完整对照所需的运行接口，不是完整算法结果。

方案二的独立 A、B、直接组合与联合学习对照已启动，[协议](runs/monitor-factorial-v1-20261112/manifest.json)包含每组 120 场机械臂评测与固定监测／直接重规划对照。最新[独立 A 阶段审计](results/monitor-factorial-v1-20261112/independent-a-audit.json)覆盖 **559 场新执行，全部有效；17 次真实模型调用，共 112,583 token**，包含共同初始化与独立搜索成本。Astra 两轮生成的四个候选均为开发集 11/12，与初始化相同；选中的候选依赖预先冻结的同分规则，尚无搜索收益。联合学习与完整评测继续运行。

单独的检查位置学习已完成 **168 场、2 次 Astra 调用、55,830 token**，见[最终审计](results/boundary-learning-v1-20261112/final-audit.json)与[详细对照](docs/program-learning-workplan-v1.md#learned-statement-boundary-placement)。独立场景中，原程序为 4/12；已有控制修改、不带检查为 10/12，原位置检查与学习位置检查也均为 10/12，状态查询依次为 80、110、114。两种检查均未触发监控告警或修复；收益来自已有控制修改，新增位置未显示收益。三套研究的完整联合、迁移与持续学习结论仍未完成。

方案一的主动诊断—算子学习联合流程现已实现并[冻结协议](runs/diagnosis-operator-factorial-v1-20261112/manifest.json)：A 单独、B 单独、独立组合、交替联合、随机固定库，以及单轨迹预测选库控制。七项机制测试与 39 次程序应用检查通过。每个主要搜索分支最多十二组完整配对试验；联合版本把主动试验反馈送入下一轮算子进化，独立组合在主动阶段前冻结算子库。最终七组各覆盖 **100 个正常场景＋60 个机械臂扰动场景**，全流程最多 1,306 次新执行、12 次模型请求。实际消耗与共同预算上限分别报告，尚无本批效果结论；不受限直接修复、文本／整段代码检索控制和方案三仍待完成。见[算法与比较范围](docs/program-learning-workplan-v1.md#active-diagnosis-coupled-to-operator-evolution)。

方案三已实现可拆分、合并、参数化的原生技能函数、完整 Python 技能体替换和基于公开状态的版本路由。[120 场原生检查全部通过审计](results/skill-structure-preflight-v1-20261112/final-audit.json)：十任务、三个程序来源的四种执行方式均为 29/30，动作和最终状态完全一致；拆分、合并未增加查询，观测路由额外读取 82 次。十一项基础测试与五项学习接口测试通过。本阶段零模型调用，尚不构成技能学习效果或持续学习结果，详见[当前实现与剩余实验](docs/program-learning-workplan-v1.md#executable-skill-structure-and-retained-versions)。

方案一的搜索与独立选择阶段已通过[重建审计](results/diagnosis-operator-factorial-v1-20261112/search-audit-v2.json)：**186 次有效原生执行、12 次 Astra 请求、271,173 token**。五个分支各完成十二组配对试验；十八个新算子的来源、主动选择、后验与停止条件均已核对。最终迁移评测仍在运行，此处尚无联合方法优于对照的结论。

方案三的[真实学习组件协议](runs/skill-learning-pilot-v1-20261112/manifest.json)已冻结：Astra 提出技能结构和完整 Python 技能体，通过完整配对执行学习版本适用范围；最多三次模型请求、300 次计划执行，最终三组各覆盖 32 个新场景。固定版本和条件路由共享本批候选数据，完整独立 A/B/联合与持续学习对照仍待后续完成。

方案二完整固定分布实验现已[全部审计通过](results/monitor-factorial-v1-20261112/final-audit.json)：**2,139 次有效原生执行、67 次 Astra 请求、386,090 token**。六项机械臂任务各十个新初始场景、正常／强扰动共 120 场每组；原程序 95/120，共享初始化、A、B、独立组合与联合方法均为 107/120。学习分配把查询由 949 降到 739，但简单阈值也达到完全相同的物理结果和查询成本，**本批未发现联合学习的额外收益**。直接重规划为 99/120，部署调用 36 次模型、171,371 token。见[完整成本与配对分析](results/monitor-factorial-v1-20261112/final-analysis.md)；自适应反例搜索、联合位置学习与更广泛迁移仍待完成。

| 程序来源 | 原程序 | 提速 | 恢复 | 提速＋恢复 | 提速＋简单标志 |
|---|---:|---:|---:|---:|---:|
| 0 | 97/100 | 98/100 | 100/100 | 98/100 | 98/100 |
| 1 | 93/100 | 91/100 | 98/100 | 95/100 | 95/100 |
| 2 | 87/100 | 95/100 | 96/100 | 95/100 | 95/100 |

The native-online reference achieves **99/100** on the same 100 scenes and is counted once. Every offline arm has zero online model calls. Recovery alone has the highest observed offline completion in each source. Compared with recovery, the combined controller reduces task-macro steps by **11.88%, 11.77%, 13.83%** on **58, 55, 57** paired successful PSM scenes, while losing some full-denominator completion. The complete report retains all ten per-task rows for each source.

## Separate manipulation disturbance evaluation: 36 scenes


| Program source | Original stress | Speed + recovery | Speed + simple flags |
|---|---:|---:|---:|
| 0 | 24/36 | 36/36 | 36/36 |
| 1 | 18/36 | 29/36 | 31/36 |
| 2 | 19/36 | 35/36 | 36/36 |

All combined arms execute without online model calls. Against recovery alone, task-macro physical steps fall by **12.86%, 12.79%, 11.45%** on **34, 28, 27** paired successful disturbance scenes. The balanced 100-scene normal scores are reported above; the original 30-scene source views remain in the historical frozen report. Complex progress monitoring does not beat simple flags in paired completion. These are separate source cohorts, not a pooled success rate.

On source-zero stress, local-only, local-first, and periodic execution all achieve **36/36**, using **0, 6, 69** model calls. The full report retains all regressions, uncertainty intervals, native service faults, and construction costs. See the [final audited analysis](results/efficiency-recovery-20261112/confirmation-main-report.md).

![Independent paired success effects](paper/confirmation/paired_effects.png)

## Earlier interface and reuse results

| Experiment | Result | Report |
|---|---|---|
| Astra native integration: 10 tasks × 10 seeds | **99/100**; 89/90 goal successes + 10/10 ActiveTrack 500-step survivals | [Full baseline](results/astra-20261107/report.md) |
| Cells vs. primitive tools: 100 matched pairs | **99/100 each**, **382 vs. 708** model replies, **4,550,805 vs. 8,525,375** total tokens | [Paired comparison](results/astra-paired-200-20261107/report.md) |
| Ten frozen seed-0 programs | **10/10** source replay; **88/90** other development scenes; no online LLM calls | [Fixed-policy evaluation](results/offline-fixed-dev1-9-20261107/report.md) |
| Budgeted repair: 3 tasks × 40 development scenes | **114/120 → 119/120**, five repaired failures, zero new regressions | [Complete repair study](results/repair-development-v3-20261107/final/README.md) |

The paired comparison reduces model replies by **46.0%** and total tokens by **46.6%**, while state-changing primitive calls remain almost identical (**421 vs. 420**). The adapter supplies exact state, expert knowledge, derived targeting points, and shared control primitives. ActiveTrack survival and tracking quality are reported separately. Repair uses a known development bank with one search replicate.

![Interface efficiency across all ten tasks](paper/figures/interface.png)

![Repair outcomes and regressions](paper/figures/repair.png)

## Reproduce and inspect

The paper can be compiled from its committed tables and vector figures without model access or a simulator:

```bash
python paper/build.py
```

See [complete manuscript reconstruction commands](paper/README.md) for earlier-study, screening, independent, and case-study assets. The generators preserve source hashes and validate report totals; the release manifest binds the integrated PDF and sources.

| Resource | Entry point |
|---|---|
| Local environment and pinned dependencies | [Installation and validation](docs/local-setup-20261107.md) |
| Native execution integration | [Native audit](docs/native-reproduction-audit.md), `repro/pyrualean_plugin/` |
| Matched-interface protocol and evaluator | [Protocol](docs/paired-mechanism-protocol-20261107.md), [code](repro/paired/README.md) |
| Frozen-policy execution | [Code and commands](repro/offline/README.md) |
| Repair protocol and evaluator | [Frozen v3 protocol](docs/repair-development-protocol-v3.md), [code](repro/repair/README.md) |
| Ten-mechanism efficiency/recovery campaign | [Progress and evidence](docs/efficiency-recovery-progress-20261112.md), [development manuscript components](paper/campaign/README.md) |
| Frozen independent confirmation | [Protocol](docs/independent-confirmation-protocol-v1.md), [analysis and manuscript commands](paper/confirmation/README.md) |
| Campaign resource accounting | [Scope and current inventory](docs/campaign-cost-accounting-v1.md) |
| Remaining BiPegTransfer seed-4 failure | [Physics diagnostic](docs/bipeg-seed4-physics-diagnostic-20261107.md) |
| Complete earlier project notes and setup commands | [Historical README](HISTORY.md) |

```bash
bash scripts/setup_third_party.sh
python3.11 -m venv envs/surrol-py311
envs/surrol-py311/bin/pip install -r requirements.txt
```

For the Astra-compatible environment, follow the version pins and launcher instructions in the local setup document. Credentials remain local. All historical failures, rejected candidates, intermediate reports, and raw experiment evidence are retained; manuscript preparation launches no new experiments.

## Repository map

- `paper/`: ICLR-format manuscript, PDF, bibliography, generated figures, evidence hashes, build scripts.
- `repro/code_as_action/`, `repro/pyrualean_plugin/`: SurRoL adapters and native PyRUA integration.
- `repro/paired/`, `repro/offline/`, `repro/repair/`: experimental protocols and execution.
- `runs/`: original programs, responses, execution ledgers, and process evidence.
- `results/`: independently checked reports, provenance, and analysis figures.
- `docs/`: frozen plans, environment instructions, diagnostics, and historical analyses.

## Upstream work

Built on [SurRoL](https://github.com/med-air/SurRoL) and [PyRUA-Lean](https://github.com/DAGroup-PKU/PyRUA-Lean). Pinned revisions are `a903fa6de40b41e1cad12ddd2d4a6758ec78e817` and `20dbb21e823030077ff4ddd4463cb91e36277515`, respectively. Upstream dependencies and retained audit snapshots keep their original licenses (SurRoL: MIT; PyRUA-Lean: Apache-2.0).

Please cite the project preprint and the relevant upstream papers; bibliographic entries are in [paper/references.bib](paper/references.bib).
