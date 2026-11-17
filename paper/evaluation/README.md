# Online-agent evaluation manuscript workspace

The current evaluation follows the [registered analysis plan](../../docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md) and [frozen 2,700-episode protocol](../../results/agent-evaluation-formal-v1-20261117/README.md). Its scope is five Astra-powered methods on ten SurRoL tasks, three requested reasoning levels, equivalent wording, execution attenuation and fresh-generation stability.

The manuscript will use the unchanged official ICLR 2027 style files already in `paper/`, with Zhaoye Wu, School of Informatics, Xiamen University. The existing `paper/main.tex` and PDF describe the earlier recovery/reuse study and remain historical until the evaluation manuscript is ready to replace them. Historical offline program results cannot populate the new online-method comparison tables.

The [working draft](working-draft.pdf) now compiles from the 1500-episode analysis snapshot: 1435 native successes, 64 physical task failures and one service interruption across 100 scene instances from ten task types. It includes the introduction, related work, full protocol, interim coverage figures, trace-linked NeedleRegrasp, PegTransfer and BiPegTransfer failure reviews, service-interruption accounting, proxy-boundary attribution, calibration and service-probe appendices. The separate CodeAct response audit retains its original 210-episode scope. The normal panel is complete, including a generated fifteen-configuration outcome/time table; the full-suite evaluation remains incomplete. Newer batches in the repository do not change the PDF's bound snapshot.

```powershell
E:\anaconda3\python.exe paper/evaluation/build.py `
  --analysis results/agent-evaluation-analysis-1500-v1-20261117/analysis.json `
  --figures results/agent-evaluation-analysis-1500-v1-20261117/figures --interim
```

Run from the repository root with `pdflatex` and `bibtex` available. The builder verifies analysis/figure identities, records the actual TeX input file, rejects unresolved references and overfull boxes, and records PDF/source hashes. Without `--interim`, it requires full audited coverage and written final abstract, results and discussion sections. Render and inspect the rebuilt PDF before publication; compilation alone is not visual verification.

## Analysis implementation

`scripts/analyze_agent_evaluation.py` reconstructs the independently audited formal ledger, creates machine-readable tables, and implements the registered paired statistical comparisons. `scripts/plot_agent_evaluation.py` exports publication figures as PDF, SVG and PNG with input/source hashes. The current [1500-episode analysis artifact](../../results/agent-evaluation-analysis-1500-v1-20261117/README.md) includes complete trace-linked review coverage for all 65 unsuccessful attempts. The [270-episode artifact](../../results/agent-evaluation-analysis-270-v1-20261117/README.md) remains a historical snapshot. The [150-episode](../../results/agent-evaluation-analysis-150-v1-20261117/README.md) and [60-episode](../../results/agent-evaluation-analysis-60-v1-20261117/README.md) artifacts remain historical snapshots. None contains a final framework ranking.

Final figures include task-by-configuration success, separate usage buckets, completion-versus-time, paired robustness changes, and scene-level three-generation outcome patterns. Final tables additionally show the framework/effort comparisons and all observed failure categories. The full manuscript requires the complete audited matrix and trace-linked failure analysis, not merely a passing analysis script.

The scientific narrative is: shared robot capabilities and information; faithful differences between agent interfaces; measured success and resource tradeoffs; return on additional reasoning; stability under controlled changes; conclusions limited to the tested interface and fixed ten-task suite. Interface disclosure explains the structured state and derived geometric helpers. No new algorithm or clinical capability is claimed.

For the final interpretation of repeated CodeAct actions, the additional
[proxy source review](../../results/agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md)
documents upstream message-text concatenation in the pinned service converter.
The current PDF already limits attribution to the received service payload;
the 1500-episode update incorporates this source-level qualification without treating it as a proven origin of repetition.
Final discussion must distinguish interface-plus-transport behavior from a
model-only or abstract-framework explanation of the failures.

The separate [1500-episode outcome and review index](../../results/agent-evaluation-outcomes-1500-v1-20261117/README.md)
consolidates 1435 successes, 50 normally returned incomplete tasks, fourteen
unsuccessful horizon exhaustions and one provider error. All 65 unsuccessful
attempts have source-verified reviews, with no pending reviews in this snapshot.
Its descriptive labels are nonexclusive and are not causal estimates. Earlier
300-episode outcome and 450-episode analysis snapshots remain historical.

The 600-episode analysis and outcome index remain historical, immutable snapshots.

The 750-episode analysis and outcome index remain historical, immutable snapshots.

The 900-episode analysis and outcome index remain historical, immutable snapshots.

The 1050-episode analysis and outcome index remain historical, immutable snapshots.

The 1200-episode analysis and outcome index remain historical, immutable snapshots.

The builder also regenerates manuscript table rows from the bound analysis and records the table manifest hash. The separately released `tables/` directory preserves the same generated rows and source identity.

The [B1 startup review](../../results/agent-evaluation-host-review-batch050-v1-20261117/README.md)
and [registered compatibility amendment](../../results/agent-evaluation-formal-v1-20261117/amendments/README.md)
are subsequent operational evidence, outside this PDF's bound 1,500-episode
snapshot. The original protocol and failed attempt are retained; this
amendment changes instruction-cache compatibility and records future source
versions without changing agent mechanisms.

The [complete B0 CodeAct response audit](../../results/agent-evaluation-codeact-block-audit-1500-v1-20261117/README.md)
covers all 300 normal-panel CodeAct attempts, including the interrupted request.
It supplements the current PDF; the PDF's original response-audit vignette
retains its explicit 210-campaign-episode scope until the next manuscript update.
