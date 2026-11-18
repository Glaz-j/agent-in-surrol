# Complete normal, wording and attenuation panels: descriptive analysis

This immutable snapshot contains **2,500 of 2,700 registered attempts**, covering
all normal (B0), equivalent-wording (B1) and execution-attenuation (B2) cases.
The additional 200 generation-stability attempts remain outside this snapshot.
There are 100 underlying task-scene instances, not 2,500 independent problems.
All five interfaces use the same Astra route and the frozen shared robot API.

The snapshot confirms **2,356 benchmark completions**. Its 144 unsuccessful or
native-unknown attempts comprise 99 incomplete normal returns, 42 environment
horizon stops, two provider interruptions and one host startup error with an
unknown native verdict. Every required case has a source-validated manual
review; none awaits annotation. There are 11,338 client requests, 136,167,862
known reported total tokens and two requests with unknown usage. Unknown usage
is not zero-filled and total tokens are not a billed-dollar estimate.

## Complete high-effort panel counts

| Interface | B0: normal | B1: wording | B2: attenuation | B2 requests |
|---|---:|---:|---:|---:|
| Direct tools | 100/100 | 100/100 | 95/100 | 697 |
| ReAct | 99/100 | 100/100 | 96/100 | 860 |
| CaP | 88/100 | 87/100 | 79/100 | 100 |
| CodeAct | 89/100 | 79/100 | 88/100 | 330 |
| Native online PyRUA | 100/100 | 99/100 | 98/100 | 449 |

Each cell uses the same 100 initial scenes. ReAct's B2 count retains one
provider interruption; CodeAct's B1 count retains one startup error whose
native verdict is unknown. The primary endpoint is confirmed completion among
all attempts. These raw counts do not establish a statistically significant
framework ranking or a causal effect of a particular code feature.

The complete B0 panel also includes low and medium effort, with 100 attempts
per configuration. At high effort, PyRUA and direct tools both complete 100/100
using 397 and 680 requests. PyRUA reports less uncached/cached input but more
output; the usage vector needs a tariff before conversion to cost.

## Artifacts

- [Analysis JSON](analysis.json), [configuration summaries](configuration_summary.csv),
  [per-task counts](task_success.csv), [completion-time curves](completion_curves.csv)
  and [actual auxiliary activity](mechanism_activity.csv).
- Four figures in PDF, SVG and PNG, with [input/output identities](figures/figures.json):
  [task heatmap](figures/task_success.png), [usage buckets](figures/usage_buckets.png),
  [completion/resource tradeoff](figures/success_resources.png), and
  [all-attempt completion over time](figures/completion_time.png).
- [Visual review](visual-review.json) binds the four actually inspected PNGs.
- [Generated LaTeX table manifest](tables/tables.json). The family-specific
  paired tables deliberately contain no inferential rows in an interim analysis.
- [Observed timing intervals](phases/phases.json), [episode CSV](phases/episode_phases.csv)
  and [configuration CSV](phases/configuration_phases.csv). The intervals overlap
  and are not an additive decomposition into model reasoning and physics.
- [Complete source-linked outcome index](../agent-evaluation-outcomes-2500-v1-20261118/README.md)
  and [frozen protocol/raw batches](../agent-evaluation-formal-v1-20261117/README.md).

The completion and protocol clocks start at request-meter creation immediately
before method dispatch. Process wall time uses the outer launcher. See the
[exact clock-origin review](../../docs/surrol-agent-evaluation-timing-origin-review-20261118.md).
Completion uses the [ten-task scoring contracts](../agent-evaluation-score-contract-v1-20261118/README.md),
including ActiveTrack's frozen 500-step adapter survival rule. StaticTrack does
not separately enforce camera roll in the frozen predicate. Tracking exposes a
shared closed-loop controller and simulator-derived centroids; manipulation
exposes geometric targets and local servo primitives.

Realized mechanism counts in this snapshot: **0 CaP helper-generation
requests** and **554 visible ReAct planning actions**. Local policy functions and
feedback loops can exist without a helper request. Visible planning actions are
not hidden model reasoning. All failed attempts contribute to these counts.

## Analysis boundary and reproduction

The registered full-matrix paired bootstrap, exact McNemar tests and Holm
families remain withheld until all 2,700 attempts are audited. B3 is unobserved
here, not a set of zero-success or zero-cost attempts. Final robustness and
three-generation figures likewise await the complete matrix. The source commit
for the 84-batch data release is `addc5951b6`.

From that data release, use new destinations (snapshots are immutable):

```bash
python scripts/analyze_agent_evaluation.py --protocol results/agent-evaluation-formal-v1-20261117/protocol.json --releases results/agent-evaluation-formal-v1-20261117 --out NEW_ANALYSIS --interim
python scripts/index_agent_evaluation_outcomes.py --protocol results/agent-evaluation-formal-v1-20261117/protocol.json --releases results/agent-evaluation-formal-v1-20261117 --out NEW_OUTCOMES
python scripts/plot_agent_evaluation.py --analysis NEW_ANALYSIS/analysis.json --out NEW_ANALYSIS/figures
python scripts/tabulate_agent_evaluation.py --analysis NEW_ANALYSIS/analysis.json --out NEW_ANALYSIS/tables --interim
python scripts/summarize_agent_evaluation_phases.py --protocol results/agent-evaluation-formal-v1-20261117/protocol.json --releases results/agent-evaluation-formal-v1-20261117 --outcomes NEW_OUTCOMES/outcomes.json --out NEW_ANALYSIS/phases --interim
```

Reconstruction requires no model requests or simulator executions. Use the
configured compatible environment for plotting. The [working PDF](../../paper/evaluation/README.md)
still binds the earlier 2,000-attempt snapshot; this release does not silently
replace it. The [earlier analysis](../agent-evaluation-analysis-2000-v1-20261118/README.md)
remains unchanged. Final paper assembly follows completion of the stability panel.
