# Outcome and failure-review index: 1500 audited episodes

This snapshot binds the first fifty published batches (000--049), available at
commit `28b4fee3e4`. The normal panel is complete over 100 scenes and all fifteen
method--effort configurations; the other three registered panels are unobserved
here. The full-suite target remains 2,700 episodes.

## Observable stopping conditions

| Category | Episodes |
|---|---:|
| native_success | 1435 |
| task_incomplete_at_return | 50 |
| environment_horizon | 14 |
| provider_error | 1 |
| Total | 1500 |

All 65 unsuccessful attempts have manual reviews verified against sealed batch
archives, native verdicts, source hashes and evidence locations. There are zero
pending reviews within this snapshot. The service interruption stays in the
all-attempt denominator, and its missing request usage remains unknown.

The source-linked labels are descriptive and nonexclusive. They do not infer
causes from model explanations or estimate the prevalence of every behavior
mentioned in review prose. In particular, label counts are not a complete count
of received repeated code. Provenance verification does not establish
counterfactual causes or distinguish upstream model output from proxy changes.

## Files and reproduction

- [outcomes.json](outcomes.json): per-episode outcomes, review bindings, configuration summaries and source identities.
- [episode_events.csv](episode_events.csv): episode events and required/completed/pending review status.
- [Analysis and review links](../agent-evaluation-analysis-1500-v1-20261117/README.md): all twenty-one failure-review batches and operational evidence.

Run the committed indexer against the fifty-batch release at `28b4fee3e4`:

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FIFTY_BATCH_RELEASE \
  --out NEW_OUTPUT_DIRECTORY
```

Schema v2 binds the indexer, archives and verified manual-review hashes. A
supplied complete review with missing cases or changed evidence is rejected.
Older index snapshots remain unchanged.
