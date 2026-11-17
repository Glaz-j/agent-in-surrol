# Outcome and review index: 2000 audited attempts

This snapshot binds published batches 000--066 at data-release commit
`aaa3cdfc2e`. The normal panel and equivalent-wording panel are complete;
execution attenuation and additional fresh generations are not included.
The registered target remains 2,700 attempts over 100 underlying scenes.

## Observable stopping conditions

| Category | Attempts |
|---|---:|
| native_success | 1900 |
| task_incomplete_at_return | 68 |
| environment_horizon | 30 |
| provider_error | 1 |
| host_or_process_error | 1 |
| Total | 2000 |

All 100 unsuccessful or native-unknown attempts have manual reviews verified
against sealed batch archives, native verdicts, source hashes and evidence
locations. There are zero pending reviews within this snapshot. The provider
interruption and host startup failure stay in the all-attempt denominator.
Missing usage remains unknown. The host startup failure occurs before a final
environment state exists, so its native verdict remains unknown rather than
being inferred from the failed process or its result placeholder.

Machine stopping conditions and source-linked review labels answer different
questions. Labels are descriptive and nonexclusive. They do not infer causes
from model explanations or count every behavior mentioned in review prose.
In particular, label counts are not a complete survey of received repeated
code. Provenance verification does not establish counterfactual causes or
distinguish upstream generation from proxy transformations.

## Files and reproduction

- [outcomes.json](outcomes.json): every attempt, its terminal category, review binding and source identity.
- [episode_events.csv](episode_events.csv): episode events and required/completed/pending review status.
- [Analysis and operational evidence](../agent-evaluation-analysis-2000-v1-20261118/README.md): configuration results, figures, source amendment and audit-only normalization correction.

The JSON retains hashes for every verified manual review and its sealed
evidence. A supplied review with missing cases, changed verdicts or changed
evidence is rejected. The registered ECM cache amendment and the audit-only
context normalization correction are included in provenance checks; neither
replaces earlier attempts.

Run the committed indexer against the 67-batch release at `aaa3cdfc2e`:

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_67_BATCH_RELEASE \
  --out NEW_OUTPUT_DIRECTORY
```

Schema v2 binds the indexer, archives and verified review hashes. This is a
complete review of the published 2,000 attempts, not of the unfinished full
matrix. Earlier snapshots remain unchanged.
