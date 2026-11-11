# Beyond Success Rates: Efficient and Reusable Robot Programs in SurRoL

**Zhaoye Wu (吴昭烨) · School of Informatics, Xiamen University (厦门大学信息学院)**

Project preprint, November 12, 2026. Written in the official ICLR 2027 LaTeX format. This is a GitHub preprint, with no conference submission or acceptance implied.

Revision 3 expands the related-work discussion to 23 cited references, adding PyRUA-REAL, event-triggered VLA inference and verified code-performance optimization. The reported experimental results remain those of the completed first phase. The reopened [efficiency and recovery campaign](../docs/efficiency-recovery-protocol-v1.md) is still being evaluated; its independent-confirmation results have not yet been added to this manuscript. [Literature verification notes](literature-notes.md) link the added references to primary sources.

The completed development screens now have [prepared manuscript components](campaign/README.md): exact methods, nine generated table files, three scientific figures and source hashes. They retain all program sources, simple controls, rejected helpers and negative results. The 1,584-case independent matrix is running; these components will be integrated with its audited results before the next complete PDF revision.

The final-result entry points are `scripts/render_confirmation_report.py` and
`paper/prepare_confirmation.py`. Both require a complete audited comparison and
reconstruct it before rendering. They currently reject the incomplete matrix;
no provisional independent numbers are baked into the published paper. A
[documented provider outage](../docs/confirmation-provider-outage-20261112.md)
left two original attempts unresolved while unchanged offline and online work
continued.

**[Read the paper (PDF)](main.pdf)** · [LaTeX source](main.tex) · [References](references.bib) · [Evidence and generated numbers](evidence.json)

The paper connects three completed results:

| Study | Result | Evidence |
|---|---|---|
| Ten-task native integration | 99/100: 89/90 goals and 10/10 full-horizon tracking survivals | [Baseline](../results/astra-20261107/report.md) |
| 100 matched interface pairs | Both 99/100; cells use 46.0% fewer replies and 46.6% fewer total tokens | [Paired comparison](../results/astra-paired-200-20261107/report.md) |
| Fixed programs and repair | 88/90 other development cases without online model calls; three-task repair 114/120 → 119/120 | [Offline](../results/offline-fixed-dev1-9-20261107/report.md), [repair](../results/repair-development-v3-20261107/final/README.md) |

The empirical focus is interface efficiency and reusable code under the current exact-state, expert-knowledge adapter. All reported repair outcomes are development-bank results. The paper includes strong simple controls, regressions, failure analysis, and complete token accounting.

## Build

The generated tables and figures are committed, so compiling does not require the simulator, model access, or Matplotlib:

```bash
python paper/build.py
```

Requires `pdflatex` and `bibtex` on PATH. Output: `paper/main.pdf`; logs: ignored `paper/build/`. The script fails on compilation errors, unresolved references, or overfull boxes.

To regenerate numerical tables and vector figures from the published reports first:

```bash
python paper/prepare.py
python paper/build.py
```

Figure generation requires a compatible NumPy/Matplotlib installation (verified with NumPy 1.26.4 and Matplotlib 3.11.2). It validates the 200 per-episode totals, repair outcomes against independently reconstructed deltas, and costs across all 30 generations. No simulator or provider is imported or called. `evidence.json` records source hashes and manifests.

## Template and release provenance

The official [ICLR template repository](https://github.com/ICLR/Master-Template/tree/master/iclr2027) supplies the unchanged `.sty` and `.bst` files. Their exact download URLs and SHA-256 hashes are in [template-provenance.json](template-provenance.json). The manuscript changes only the displayed conference-status header to “Project preprint”; typography and page geometry remain those of the template. The affiliation spelling follows the [School of Informatics website](https://informatics.xmu.edu.cn/en/).

The completed experimental snapshot is `d014694ade27a75ce9d9b85c58a06f317b71e86c`. Manuscript preparation performs no new experiments. Earlier protocols retain their original, pre-execution wording; the final reports give their completed status.

## 中文说明

本稿以“成功率接近饱和之后，如何减少模型交互并复用机器人程序”为主线。正文采用明确、直接的论述，实验设置统一交代状态观测和专家知识条件。文章包括摘要、引言、相关工作、系统与协议、配对实验、固定程序与修复、讨论、结论、复现说明、参考文献和附录。

本文当前实验部分保留第一阶段的完整结果。2026-11-12 已按新的研究目标重新启动效率、恢复、多来源程序与独立确认实验；这些实验完成后再统一改写论文主线。知识消融及第二平台 benchmark 尚未执行，不计入本文。历史记录、原始失败和审计文件完整保留。
