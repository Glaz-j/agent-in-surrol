# Interim analysis: 150 audited episodes

This snapshot reconstructs published batches 000 through 004 of the frozen 2,700-episode evaluation. It contains 142 native successes and eight failures, covering ten distinct task-scene instances across six task types. All observations are in B0. B1, B2 and B3 remain unobserved in this snapshot.

The [analysis JSON](analysis.json) records input batch hashes, analysis source identity, configuration summaries and the planned denominators. Confirmatory paired comparisons are withheld until complete coverage. No missing episode is counted as a failure or assigned zero cost.

## Tables and figures

- [Configuration summary](configuration_summary.csv): completion and all-attempt usage, requests and timing.
- [Task counts](task_success.csv): successes and attempts per task/configuration.
- [Completion curves](completion_curves.csv): fraction of all attempts physically completed by each elapsed-time threshold.
- [Figure provenance](figures/figures.json): analysis, plotting source and all PDF/SVG/PNG hashes.
- [Task coverage](figures/task_success.pdf), [usage buckets](figures/usage_buckets.pdf) and [completion time](figures/completion_time.pdf): each explicitly labeled interim.

The eight failures occur in the first two audited NeedleRegrasp scenes. Their [complete descriptive review](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md) is separate from aggregate statistics. Low usage by a failed policy must not be interpreted as successful-task efficiency. All-attempt completion curves retain failed cases in the denominator.

## Reproduction

Use a release directory containing only the first five published batches, then run:

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FIRST_FIVE_BATCHES_RELEASE \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/figures
```

The figures were generated with the pinned WSL Python environment (NumPy 1.26.4, Matplotlib 3.11.2), without altering the active experiment runtime. The corresponding [150-episode paper snapshot](https://github.com/Glaz-j/pyrua-surrol/blob/9f1a881223/paper/evaluation/working-draft.pdf) is preserved in Git history and links the versioned failure evidence. The [current manuscript guide](../../paper/evaluation/README.md) identifies the newer bound snapshot. Final paper conclusions still require the complete matrix.
