# Online-agent evaluation manuscript workspace

The current evaluation follows the [registered analysis plan](../../docs/surrol-agent-evaluation-analysis-plan-v1-20261117.md) and [frozen 2,700-episode protocol](../../results/agent-evaluation-formal-v1-20261117/README.md). Its scope is five Astra-powered methods on ten SurRoL tasks, three requested reasoning levels, equivalent wording, execution attenuation and fresh-generation stability.

The manuscript will use the unchanged official ICLR 2027 style files already in `paper/`, with Zhaoye Wu, School of Informatics, Xiamen University. The existing `paper/main.tex` and PDF describe the earlier recovery/reuse study and remain historical until the evaluation manuscript is ready to replace them. Historical offline program results cannot populate the new online-method comparison tables.

An eight-page [working draft](working-draft.pdf) now compiles from the 150-episode analysis snapshot: 142 native successes and eight failures across ten scene instances from six task types. It includes the introduction, related work, full protocol, interim coverage figures, the complete first failure-batch review, calibration and service-probe appendices. Its coverage is explicitly incomplete; it is not the final evaluation paper or a full-suite ranking. Newer batches in the repository do not change the PDF's bound snapshot.

```powershell
E:\anaconda3\python.exe paper/evaluation/build.py `
  --analysis results/agent-evaluation-analysis-150-v1-20261117/analysis.json `
  --figures results/agent-evaluation-analysis-150-v1-20261117/figures --interim
```

Run from the repository root with `pdflatex` and `bibtex` available. The builder verifies analysis/figure identities, records the actual TeX input file, rejects unresolved references and overfull boxes, and records PDF/source hashes. Without `--interim`, it requires full audited coverage and written final abstract, results and discussion sections. Render and inspect the rebuilt PDF before publication; compilation alone is not visual verification.

## Analysis implementation

`scripts/analyze_agent_evaluation.py` reconstructs the independently audited formal ledger, creates machine-readable tables, and implements the registered paired statistical comparisons. `scripts/plot_agent_evaluation.py` exports publication figures as PDF, SVG and PNG with input/source hashes. The current [150-episode analysis artifact](../../results/agent-evaluation-analysis-150-v1-20261117/README.md) adds observed task failures to the displays. The first [60-episode interim artifact](../../results/agent-evaluation-analysis-60-v1-20261117/README.md) is retained as a historical snapshot. Neither contains a final framework ranking.

Final figures include task-by-configuration success, separate usage buckets, completion-versus-time, paired robustness changes, and scene-level three-generation outcome patterns. Final tables additionally show the framework/effort comparisons and all observed failure categories. The full manuscript requires the complete audited matrix and trace-linked failure analysis, not merely a passing analysis script.

The scientific narrative is: shared robot capabilities and information; faithful differences between agent interfaces; measured success and resource tradeoffs; return on additional reasoning; stability under controlled changes; conclusions limited to the tested interface and fixed ten-task suite. Interface disclosure explains the structured state and derived geometric helpers. No new algorithm or clinical capability is claimed.
