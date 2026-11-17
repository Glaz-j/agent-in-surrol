# Outcome and failure-review index: 600 audited episodes

This descriptive snapshot binds the first twenty published batches (000--019),
all in B0, available at commit `1e780d6144`. It covers 40 scenes across all ten
task types, not the complete 2,700-episode benchmark or a final framework ranking.

## Observable stopping conditions

| Category | Episodes |
|---|---:|
| native_success | 565 |
| task_incomplete_at_return | 27 |
| environment_horizon | 7 |
| provider_error | 1 |
| Total | 600 |

All 35 unsuccessful attempts have manual reviews verified against their sealed
batch archives: verdicts, source hashes and evidence locations match. There are
zero pending reviews within these 600 rows. The provider-error attempt remains
in the all-attempt denominator and its missing request usage remains unknown.
Normal program return and successful tool execution do not imply task success.

The source-linked annotations are descriptive and nonexclusive. The index does
not infer causes from model explanations. Annotation labels are not an exhaustive
count of every behavior mentioned in review prose; in particular, their counts
must not be interpreted as the prevalence of received repeated code. Provenance
checks do not establish counterfactual causes or distinguish upstream model
output from proxy transformations.

## Files and reproduction

- [outcomes.json](outcomes.json): per-episode signals, stopping categories, review bindings and configuration summaries.
- [episode_events.csv](episode_events.csv): episode-level table with required, completed and pending review status.
- [Analysis and review links](../agent-evaluation-analysis-600-v1-20261117/README.md): all eight failure-review batches and operational evidence.

Run the following against the release directory at `1e780d6144`, containing
exactly these twenty batches:

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_TWENTY_BATCH_RELEASE \
  --out NEW_OUTPUT_DIRECTORY
```

Schema v2 records the indexer, archives and manual-review hashes. Missing reviews
remain pending; incomplete coverage or mismatched source bindings in a supplied
complete review is rejected. Historical index snapshots remain unchanged.
