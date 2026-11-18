# Beyond Success Rates: Efficient and Reusable Robot Programs in SurRoL

Historical recovery and reuse study. The current paired online-agent evaluation is available in the [evaluation paper](evaluation/main.pdf).


**Zhaoye Wu (吴昭烨) · School of Informatics, Xiamen University (厦门大学信息学院)**

Project preprint, November 12, 2026, revision 5. Written in the official ICLR 2027 format. This is a GitHub preprint, not a conference acceptance or submission claim.

**[Paper PDF](main.pdf)** · [LaTeX](main.tex) · [24 references](references.bib) · [Integrated release evidence](research-evidence.json) · [Complete independent report](../results/efficiency-recovery-20261112/confirmation-main-report.md)

The manuscript integrates the earlier ten-task interface/reuse study, ten completed mechanism screens, the frozen 1,584-attempt independent evaluation, and a 700-attempt extension that balances every source and offline arm to ten tasks × ten normal scenes. It separates physical motion, bounded local recovery, online inference, and the cost of constructing and selecting programs. All source cohorts, simple controls, regressions, and negative screens remain visible.

| Independent comparison | Result |
|---|---|
| Original → combined, disturbed scenes | Source 0: 24/36 → 36/36; source 1: 18/36 → 29/36; source 2: 19/36 → 35/36 |
| Combined vs. recovery-only motion | Task-macro step reductions of 12.86%, 12.79%, 11.45% on 34, 28, 27 paired successful disturbance scenes |
| Balanced normal completion, recovery / combined | Source 0: 100/100 / 98/100; source 1: 98/100 / 95/100; source 2: 96/100 / 95/100 |
| Simple flags, disturbed scenes | 36/36, 31/36, 36/36; richer monitoring shows no paired success gains over flags |
| Source-zero local-only / local-first / periodic | All 36/36; actual model calls 0 / 6 / 69 |

All 1,584 original attempts are included. Two documented provider faults remain in the native reference: one after ActiveTrack's physical completion, one before any NeedlePick action with an unknown policy endpoint. They were not replaced. The five offline factorial arms are unaffected. Native comparisons are exploratory and service-inclusive; motion comparisons report their shared-success denominators.

The campaign ledger contains 4,043 physical attempts, with thirty earlier source-construction episodes charged separately, and 13,110,464 known tokens plus three requests of unknown usage. It includes discarded research, not only deployment of the selected controller. Earlier first-phase experiments retain their own accounting scope.

The [balanced normal report](../results/normal-extension-v1-20261112/report.md) covers 1,500 offline episodes plus one shared 100-episode native online reference. All 700 added attempts passed the final audit and used zero model requests or tokens. This is a post-analysis coverage extension on already exposed scenes, not a new blind test. Its twelve supplemental success contrasts do not pass the within-source Holm correction. The original 36-scene disturbance panel remains separate.

## Build and reconstruct

The generated tables and figures are committed. Build without model access or simulator execution:

```bash
python paper/build.py
```

Requires `pdflatex` and `bibtex` on PATH. The build rejects compilation errors, unresolved references, and overfull boxes. Output is `paper/main.pdf`; logs stay in ignored `paper/build/`.

To reconstruct numerical assets from the published reports:

```bash
python paper/prepare.py
python paper/prepare_campaign.py
python paper/prepare_confirmation.py results/efficiency-recovery-20261112/confirmation-main-paired-final.json
python paper/prepare_balanced.py results/normal-extension-v1-20261112/balanced-normal-final.json
python paper/prepare_case_studies.py results/efficiency-recovery-20261112/confirmation-main-final-audit.json
python paper/build.py
python paper/prepare_release.py
```

Use a compatible NumPy/Matplotlib environment; generation was verified with Python 3.11.17, NumPy 1.26.4 and Matplotlib 3.11.2. The confirmation generator reconstructs the complete comparison before rendering. `prepare_release.py` checks component hashes, final coverage, bibliography keys, and agreement between all confirmation result hashes and the resource inventory before binding the integrated source and PDF. It makes no model or simulator calls. PDF regeneration changes metadata and therefore requires a new release hash.

The [confirmation guide](confirmation/README.md) documents independent auditing and exclusive output paths. Use fresh paths when repeating audits rather than overwriting the published reports. [Development components](campaign/README.md) retain all screening tables. [Literature notes](literature-notes.md) record primary-source verification. The original [first-phase evidence](evidence.json) remains a historical component; [research-evidence.json](research-evidence.json) is the integrated release entry point.

## Format and provenance

The official [ICLR template repository](https://github.com/ICLR/Master-Template/tree/master/iclr2027) supplies unchanged `.sty` and `.bst` files, with [download provenance](template-provenance.json). The displayed status header reads “Project preprint.” The affiliation follows the [School of Informatics website](https://informatics.xmu.edu.cn/en/).

The independent protocol was published at `4768a562` before its first scene. The complete final evidence was published at `f57add340`. The extension protocol was published at `2069d4ec2` before its first additional episode; complete extension results were published at `b00a85fbb`. Manuscript integration adds no robot trials or model requests and changes no frozen algorithm or analysis. All primary comparisons use the declared sources and scenarios; complex monitoring was not retrospectively replaced after observing its simple control.

## 中文说明

本稿已整合十项机制筛选、完整独立确认、统一十任务各十场的正常条件扩展、24 条相关工作与构建到部署的成本统计。结果支持“动作参数优化＋有界局部恢复”在扰动下改善执行，同时明确保留正常抓取回退与复杂监控不优于简单标志的结果。下一项有实质意义的研究是恢复动作的适用性和抓取状态修复，其增量需要在新的开发与独立场景上验证；本文不把未完成的新算法列为贡献。
