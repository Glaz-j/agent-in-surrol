# Online-agent evaluation manuscript

**Evaluating Astra-Powered Robot Agents in SurRoL: Success, Reasoning Effort,
and Execution Cost**

Zhaoye Wu, School of Informatics, Xiamen University.

The [working manuscript](working-draft.pdf) uses the unchanged official ICLR
2027 style and contains eleven visually reviewed pages. It binds the complete
normal and equivalent-wording panels: **2,000 attempts, 1,900 confirmed native
successes, 98 unsuccessful physical executions, one provider interruption, and
one host startup failure with an unknown native verdict**. The underlying set
contains 100 shared task-scene instances. Attenuation and additional fresh
generations remain outside this PDF. The full registered study requires 2,700
attempts; this manuscript is an interim evaluation, not the completed study.

The manuscript includes related work, method distinctions, the frozen protocol,
generated normal and wording tables, resource and timing figures, trace-linked
failure descriptions, and operational deviations. The review index covers all
100 unsuccessful or native-unknown attempts in this snapshot. Final paired
comparisons and recommendations await the complete matrix.

## Build and verification

Run from the repository root with `pdflatex` and `bibtex` available:

```powershell
E:\anaconda3\python.exe paper/evaluation/build.py `
  --analysis results/agent-evaluation-analysis-2000-v1-20261118/analysis.json `
  --figures results/agent-evaluation-analysis-2000-v1-20261118/figures --interim
```

The builder verifies analysis/figure identities, regenerates the LaTeX table
rows, records actual compiler inputs, and rejects unresolved references and
overfull boxes. It binds the PDF, sources, analysis and figure/table manifests
in [working-draft-evidence.json](working-draft-evidence.json). The
[visual-review manifest](working-draft-visual-review.json) binds the final PDF
and all eleven rendered page images. A final build from this incomplete matrix
is explicitly rejected. Any rebuild requires renewed render-and-inspect review.

Without `--interim`, the builder requires all 2,700 audited attempts and written
final abstract, results and discussion sections. A passing analyzer or compiler
alone does not establish a complete paper.

## Data and interpretation

The later [2,500-attempt analysis](../../results/agent-evaluation-analysis-2500-v1-20261118/README.md)
completes B0, B1 and B2 with four reviewed figures, observed-time summaries and
all 144 required failure/unknown reviews. It remains an interim full-suite
analysis: B3 and final confirmatory comparisons are pending. The PDF above
continues to bind 2,000 attempts; these newer data are not silently inserted.

- [Bound 2,000-attempt analysis](../../results/agent-evaluation-analysis-2000-v1-20261118/README.md): denominators, usage, timing, generated tables and figure provenance.
- [Bound outcome index](../../results/agent-evaluation-outcomes-2000-v1-20261118/README.md): all 100 required source-verified reviews and stopping conditions.
- [Current audited progress](../../results/agent-evaluation-formal-v1-20261117/progress.md): newer batches do not silently enter this PDF.
- [Complete B0 CodeAct audit](../../results/agent-evaluation-codeact-block-audit-1500-v1-20261117/README.md): all 300 normal-panel CodeAct attempts; its scope remains distinct from the full-suite attempt count.
- [Proxy source review](../../results/agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md): message concatenation is documented; the upstream origin of repeated received code remains unresolved.
- [Host review](../../results/agent-evaluation-host-review-batch050-v1-20261117/README.md), [registered source amendment](../../results/agent-evaluation-formal-v1-20261117/amendments/README.md), and [audit-only context correction](../../results/agent-evaluation-context-normalization-review-v1-20261117/README.md): retained attempts and explicit source/audit changes, now disclosed in the appendix.
- [Native BiPegTransfer predicate review](../../results/agent-evaluation-native-predicate-review-v1-20261118/README.md): later B2 evidence, outside this PDF's 2,000-attempt snapshot. The frozen native predicate checks object XY and height, without separately scoring a handoff sequence. Five sealed paired endpoints and four source pins are independently checked; no scoring or experiment changes are introduced.
- [Frozen ten-task scoring contract](../../results/agent-evaluation-score-contract-v1-20261118/README.md): source-bound endpoint definitions for the final paper. Nine tasks use native success events; ActiveTrack uses the frozen 500-step survival rule. StaticTrack's implemented criterion does not separately enforce camera roll. This later documentation changes no score and is not silently inserted into the current PDF.
- [Primary-source citation review](../../results/agent-evaluation-reference-review-v1-20261118/README.md): metadata and broad-description checks for all 13 works cited by the bound working sources. Final text changes require a renewed coverage/claim check.

The scientific narrative compares faithful agent interfaces under common robot
capabilities and information, then examines success/resource tradeoffs,
requested reasoning, controlled variations and fresh-generation consistency.
Structured state and derived geometric helpers are disclosed. Service latency
is not identified with unobserved model reasoning, and native physical outcomes
are distinguished from code return and individual motion completion.

Final figures additionally cover the joint success/resource view, paired
robustness changes and scene-level three-generation patterns. The joint view
keeps three usage buckets separate, uses marker shape for requested effort,
and shows descriptive Wilson completion intervals. A configuration with
incomplete usage is omitted from that resource axis and explicitly counted;
its completion remains in the all-attempt data and tables.
The [completion-label review](../../docs/surrol-agent-evaluation-figure-label-review-20261118.md)
checks the generator's wording against the frozen scoring contract. Newly
generated cross-task figures use benchmark completion; the existing PDF and
its bound historical figure snapshot remain unchanged.
Final analysis preserves the registered paired
bootstrap/McNemar comparisons, all-attempt accounting and missing-value rules.
It also exports realized request roles and visible planning actions in
`mechanism_activity.csv`; see the
[analysis-extension validation](../../results/agent-evaluation-activity-validation-v1-20261118/README.md).
The final text must distinguish available recursive helper generation from
actual helper calls, and visible ReAct actions from internal model reasoning.
The final analysis also exports audited per-episode request waiting separately
from protocol/process timing. For the separate recorded tool-turn intervals,
run the postprocessing below against the matching full outcome index:

```bash
python scripts/summarize_agent_evaluation_phases.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases results/agent-evaluation-formal-v1-20261117 \
  --outcomes FULL_OUTCOME_DIRECTORY/outcomes.json \
  --out NEW_PHASE_DIRECTORY
```

The script binds protocol, batch, case, result and outcome-index identities.
Its intervals are not additive: tool execution can include nested helper
requests, and tool-turn time includes interpreter/adapter work. No pure physics
or internal model reasoning time is inferred by subtraction. Incomplete matrix
processing requires an explicit `--interim` flag and a matching partial index.

The manuscript makes claims about the tested interface plus service route,
not a universal ranking of original systems or clinical capability.

Earlier analysis snapshots remain immutable. The previous B0-only working
manuscript is retained in Git history at `d0c2b078a8`. The separate
`paper/main.tex` and PDF describe the historical recovery/reuse study; historical
offline-program results do not populate this online evaluation.
