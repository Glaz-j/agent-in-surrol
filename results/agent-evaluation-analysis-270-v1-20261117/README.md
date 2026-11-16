# Interim analysis: 270 audited episodes

This snapshot reconstructs published batches 000 through 008 of the frozen
2,700-episode evaluation, released through commit `42389b609b`. It contains
260 native successes and ten failures, covering 18 task-scene instances across
nine task types. BiPegTransfer is not yet observed. All observations are in B0;
B1, B2 and B3 remain unobserved in this snapshot. There are 1,008 client requests.

The [analysis JSON](analysis.json) records input batch hashes, analysis source
identity, configuration summaries and planned denominators. Confirmatory
paired comparisons remain withheld until complete coverage. Missing episodes
are not failures and receive no invented zero cost.

## Tables and figures

- [Configuration summary](configuration_summary.csv): completion and all-attempt usage, requests and timing.
- [Task counts](task_success.csv): successes and attempts per task/configuration.
- [Completion curves](completion_curves.csv): fraction of all attempts physically completed by each elapsed-time threshold.
- [Figure provenance](figures/figures.json): analysis, plotting source and all PDF/SVG/PNG hashes.
- [Task coverage](figures/task_success.pdf), [usage buckets](figures/usage_buckets.pdf) and [completion time](figures/completion_time.pdf): explicitly labeled interim.

Eight failures occur in the first two audited NeedleRegrasp scenes and two in
one PegTransfer scene. The complete descriptive reviews for
[NeedleRegrasp](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md)
and [PegTransfer](../agent-evaluation-formal-v1-20261117/batches/batch_006_B0/cause-review.md)
are separate from aggregate statistics and collectively cover all ten failures
in this snapshot. Low usage by an unsuccessful policy is not successful-task
efficiency; completion curves retain failures in their denominators.

The separate [CodeAct response audit](../agent-evaluation-codeact-block-audit-210-v1-20261117/README.md)
covers its explicitly recorded 210-episode snapshot, not all 270 episodes here.
It distinguishes repetition already present in received payloads from local
execution duplication, and includes successful cases with repeated blocks.

## Reproduction

Use the release directory at commit `42389b609b`, containing only the first nine
published batches, then run the current committed analysis and plotting scripts:

```bash
python scripts/analyze_agent_evaluation.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_NINE_BATCH_RELEASE \
  --out NEW_ANALYSIS_DIRECTORY --interim
python scripts/plot_agent_evaluation.py \
  --analysis NEW_ANALYSIS_DIRECTORY/analysis.json \
  --out NEW_ANALYSIS_DIRECTORY/figures
```

Figures use the pinned WSL Python environment (NumPy 1.26.4, Matplotlib 3.11.2).
The [paper working draft](../../paper/evaluation/README.md) documents its bound
snapshot and build instructions. Final conclusions require the complete matrix.
