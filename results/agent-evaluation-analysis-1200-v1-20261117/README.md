# Interim analysis: 1200 audited episodes

This snapshot reconstructs published batches 000 through 039 of the frozen
2,700-episode evaluation, released through commit `a988ca43d4`. It contains
1139 native successes, 60 unsuccessful physical executions and one service
interruption across 80 task-scene instances from ten task types.
All ten task types are observed, with incomplete scene coverage. All observations belong to B0; B1, B2 and
B3 remain unobserved. The snapshot includes 5,353 client requests and
63,961,409 known reported tokens, with one request's usage unknown.

The [analysis JSON](analysis.json) binds the source and input batch hashes,
configuration summaries and registered denominators. Confirmatory paired
comparisons remain withheld until full coverage. Missing episodes are not
failures; missing usage is not zero. This is not a final method ranking.

## Tables and figures

- [Configuration summary](configuration_summary.csv): completion, all-attempt usage, requests and timing.
- [Task counts](task_success.csv): observed successes and attempts per configuration.
- [Completion curves](completion_curves.csv): confirmed physical completion by elapsed-time threshold, with all attempts in the denominator.
- [Figure provenance](figures/figures.json): analysis, plotting source and all figure hashes.
- [Task coverage](figures/task_success.pdf), [usage buckets](figures/usage_buckets.pdf) and [completion time](figures/completion_time.pdf): explicitly labeled interim.

The CodeAct-low group contains an interrupted request with unknown usage.
Affected usage bars are replaced by question marks, while known subtotals and
unknown-record counts remain in the data. Incomplete accounting does not
justify a zero-cost request or a complete mean-usage claim. The separate
non-scene service diagnostic is outside the formal denominator and accounted
for in its operational review.

## Trace-linked review coverage

The complete manual reviews for batches
[004](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md),
[006](../agent-evaluation-formal-v1-20261117/batches/batch_006_B0/cause-review.md),
[009](../agent-evaluation-formal-v1-20261117/batches/batch_009_B0/cause-review.md),
[013](../agent-evaluation-formal-v1-20261117/batches/batch_013_B0/cause-review.md),
[016](../agent-evaluation-formal-v1-20261117/batches/batch_016_B0/cause-review.md),
[017](../agent-evaluation-formal-v1-20261117/batches/batch_017_B0/cause-review.md),
[018](../agent-evaluation-formal-v1-20261117/batches/batch_018_B0/cause-review.md),
[019](../agent-evaluation-formal-v1-20261117/batches/batch_019_B0/cause-review.md),
[026](../agent-evaluation-formal-v1-20261117/batches/batch_026_B0/cause-review.md),
[027](../agent-evaluation-formal-v1-20261117/batches/batch_027_B0/cause-review.md),
[028](../agent-evaluation-formal-v1-20261117/batches/batch_028_B0/cause-review.md),
[030](../agent-evaluation-formal-v1-20261117/batches/batch_030_B0/cause-review.md),
[031](../agent-evaluation-formal-v1-20261117/batches/batch_031_B0/cause-review.md),
[032](../agent-evaluation-formal-v1-20261117/batches/batch_032_B0/cause-review.md),
[034](../agent-evaluation-formal-v1-20261117/batches/batch_034_B0/cause-review.md),
[035](../agent-evaluation-formal-v1-20261117/batches/batch_035_B0/cause-review.md),
[036](../agent-evaluation-formal-v1-20261117/batches/batch_036_B0/cause-review.md),
and [038](../agent-evaluation-formal-v1-20261117/batches/batch_038_B0/cause-review.md)
cover all 61 unsuccessful attempts in this snapshot. Their machine-readable
annotations bind descriptive statements to sealed sources. Provenance
validation does not establish counterfactual causes.

The [service interruption review](../agent-evaluation-service-review-batch009-v1-20261117/README.md)
preserves the HTTP 408 response, unknown usage and separately metered
diagnostic. The [CodeAct response audit](../agent-evaluation-codeact-block-audit-210-v1-20261117/README.md)
retains its original 210-episode scope. Its
[proxy source review](../agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md)
explains an upstream message-concatenation ambiguity without attributing the
observed duplicate blocks to a proven upstream cause.

## Reproduction

Use the release directory at commit `a988ca43d4`, containing exactly the first
40 published batches, then run the committed analysis and plotting scripts:

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FORTY_BATCH_RELEASE \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/figures
```

Figures use the pinned WSL Python environment (NumPy 1.26.4, Matplotlib 3.11.2).
The [paper working draft](../../paper/evaluation/README.md) documents its bound
snapshot and build instructions. Final conclusions require the complete matrix.
