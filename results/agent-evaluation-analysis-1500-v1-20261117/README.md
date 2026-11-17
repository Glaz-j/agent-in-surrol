# Complete normal panel: 1500 audited episodes

This interim full-suite snapshot binds published batches 000 through 049 at
commit `28b4fee3e4`. B0 is complete: 100 shared initial scenes (ten tasks by
ten seeds), five methods and three requested reasoning levels. The separate
wording, attenuation and fresh-generation panels remain outside this snapshot.
The full registered study still requires 2,700 episodes.

B0 contains 1,435 native successes, 64 unsuccessful physical executions and one
service interruption. All 100 scene IDs have distinct verified physical states
within task and matched information/runtime fingerprints across configurations.
There are 6,602 client requests and 78,791,613 known reported tokens; one
interrupted request has unknown usage.

## Descriptive normal-panel findings

| Method | Low | Medium | High |
|---|---:|---:|---:|
| Direct tools | 99/100 | 98/100 | 100/100 |
| ReAct | 98/100 | 100/100 | 99/100 |
| Code as Policies | 87/100 | 87/100 | 88/100 |
| CodeAct | 94/100 | 97/100 | 89/100 |
| Native online PyRUA | 99/100 | 100/100 | 100/100 |

At requested high effort, PyRUA and direct tools each complete all 100 normal
scenes with 397 and 680 client requests, respectively. These are descriptive
counts on the common fixed suite. Prespecified confirmatory comparisons remain
withheld until the complete matrix is audited. All-success samples do not
establish equivalence or a general completion guarantee.

## Tables, figures and provenance

- [Analysis JSON](analysis.json): source hashes, denominators, configuration summaries and batch provenance.
- [Configuration summary](configuration_summary.csv): all-attempt completion, usage, requests and timing.
- [Task counts](task_success.csv) and [completion curves](completion_curves.csv): exact figure inputs.
- [Figure provenance](figures/figures.json): input, plotting source and PDF/SVG/PNG hashes.
- [Task completion](figures/task_success.pdf), [usage buckets](figures/usage_buckets.pdf) and [completion time](figures/completion_time.pdf).
- [Table provenance](tables/tables.json): analysis, table-generator and generated LaTeX hashes.
- [B0 outcomes](tables/b0-outcomes.tex) and [usage](tables/b0-usage.tex): manuscript rows generated directly from this analysis.

Timing summaries distinguish observed protocol returns from physical completion
conditional on success. Completion curves keep every attempted episode in the
denominator. Usage is reported by uncached input, cached input and output;
reported reasoning is a subset of output. The interrupted CodeAct-low request
retains unknown usage. Affected figure bars are marked unknown, and incomplete
table subtotals carry a dagger. No verified price tariff is assumed.

## Complete trace-linked failure review

All 65 unsuccessful attempts have source-verified reviews, with zero pending
reviews in the [outcome index](../agent-evaluation-outcomes-1500-v1-20261117/README.md).
The observable endings are 50 incomplete normal returns, 14 unsuccessful horizon
exhaustions and one provider error. Review batches: [004](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md), [006](../agent-evaluation-formal-v1-20261117/batches/batch_006_B0/cause-review.md), [009](../agent-evaluation-formal-v1-20261117/batches/batch_009_B0/cause-review.md), [013](../agent-evaluation-formal-v1-20261117/batches/batch_013_B0/cause-review.md), [016](../agent-evaluation-formal-v1-20261117/batches/batch_016_B0/cause-review.md), [017](../agent-evaluation-formal-v1-20261117/batches/batch_017_B0/cause-review.md), [018](../agent-evaluation-formal-v1-20261117/batches/batch_018_B0/cause-review.md), [019](../agent-evaluation-formal-v1-20261117/batches/batch_019_B0/cause-review.md), [026](../agent-evaluation-formal-v1-20261117/batches/batch_026_B0/cause-review.md), [027](../agent-evaluation-formal-v1-20261117/batches/batch_027_B0/cause-review.md), [028](../agent-evaluation-formal-v1-20261117/batches/batch_028_B0/cause-review.md), [030](../agent-evaluation-formal-v1-20261117/batches/batch_030_B0/cause-review.md), [031](../agent-evaluation-formal-v1-20261117/batches/batch_031_B0/cause-review.md), [032](../agent-evaluation-formal-v1-20261117/batches/batch_032_B0/cause-review.md), [034](../agent-evaluation-formal-v1-20261117/batches/batch_034_B0/cause-review.md), [035](../agent-evaluation-formal-v1-20261117/batches/batch_035_B0/cause-review.md), [036](../agent-evaluation-formal-v1-20261117/batches/batch_036_B0/cause-review.md), [038](../agent-evaluation-formal-v1-20261117/batches/batch_038_B0/cause-review.md), [040](../agent-evaluation-formal-v1-20261117/batches/batch_040_B0/cause-review.md), [043](../agent-evaluation-formal-v1-20261117/batches/batch_043_B0/cause-review.md), [048](../agent-evaluation-formal-v1-20261117/batches/batch_048_B0/cause-review.md).

Annotations bind statements to sealed files and evidence locations. They are
descriptive and nonexclusive, without counterfactual causal claims. The
[service review](../agent-evaluation-service-review-batch009-v1-20261117/README.md)
retains the interrupted request and separately metered diagnostic. The
[CodeAct response audit](../agent-evaluation-codeact-block-audit-210-v1-20261117/README.md)
retains its 210-episode scope; the
[proxy source review](../agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md)
documents message concatenation without proving its responsibility for repetition.

## Reproduction

Run the scripts from this snapshot's publishing revision against the data
release at `28b4fee3e4`, containing exactly the first fifty published batches,
and choose fresh output directories:

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FIFTY_BATCH_RELEASE \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/figures
python scripts/tabulate_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/tables --interim
```

Figures use the pinned WSL Python environment (NumPy 1.26.4, Matplotlib 3.11.2).
The [manuscript workspace](../../paper/evaluation/README.md) records the bound
PDF and build command. Prior snapshots remain immutable.
