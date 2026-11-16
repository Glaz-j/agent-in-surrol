# Outcome and failure-review index: 300 audited episodes

This is a descriptive snapshot of the first ten published batches, all in B0.
It covers 300 of the registered 2,700 attempts, not a complete benchmark or a
framework ranking. The manuscript PDF remains bound to its separate 270-episode
snapshot until rebuilt and visually reviewed.

## Observable stopping conditions

| Category | Episodes |
|---|---:|
| Native success | 285 |
| Task incomplete at normal return | 11 |
| Environment horizon exhausted without success | 3 |
| Provider error | 1 |
| Total | 300 |

These mutually exclusive terminal categories retain separate infrastructure,
timeout, horizon and tool-error signals in each row. Normal protocol return and
successful Python execution do not imply physical task success. Conversely, an
intermediate tool error followed by recovery would not be counted as an episode
failure. No such successful-with-tool-error episode occurs in this snapshot.

The provider-error case has native success false at zero physical steps. It
remains in the all-attempt denominator; its missing request usage remains unknown.
See the [service review](../agent-evaluation-service-review-batch009-v1-20261117/README.md)
for the separately accounted diagnostic and continuation decision.

## Complete review coverage of the published failures

All **15** unsuccessful attempts in this snapshot have manual reviews whose
coverage, verdicts, source hashes and source locations were checked again against
the sealed batch archives. There are **zero pending reviews in these 300 rows**.
This does not mean the full formal matrix or final paper is complete.

| Manual descriptive label | Episodes carrying the label |
|---|---:|
| Unsuccessful physical execution | 12 |
| Repeated ineffective actions | 1 |
| Repeated blocks in received service output | 2 |
| Environment horizon exhausted | 3 |
| Provider request timeout | 1 |
| Unknown provider usage | 1 |

Labels are nonexclusive and their counts must not be added to obtain a failure
total. They preserve the original manual annotations; the index does not infer
causes from model-written explanations. Provenance checks do not establish a
counterfactual cause, and received duplicate blocks cannot be attributed uniquely
to the model rather than upstream transport.

The verified source reviews are [batch 004](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md),
[batch 006](../agent-evaluation-formal-v1-20261117/batches/batch_006_B0/cause-review.md),
and [batch 009](../agent-evaluation-formal-v1-20261117/batches/batch_009_B0/cause-review.md).

## Files and reproduction

- `outcomes.json`: per-episode signals, terminal categories, manual labels,
  source bindings, review coverage and per-configuration event summaries.
- `episode_events.csv`: the corresponding episode-level table, including
  `requires_cause_review`, `needs_cause_review` and `cause_review_status`.

Schema v2 distinguishes cases that require review from cases still awaiting it.
Missing sidecars leave cases pending; a purported complete sidecar with wrong
archive bindings, omitted failures, invalid evidence citations or duplicate
within-episode labels is rejected. Earlier v1 snapshots remain historical.

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases results/agent-evaluation-formal-v1-20261117 \
  --out NEW_OUTPUT_DIRECTORY
```

Run against the repository revision containing exactly these ten published
batches to reproduce this coverage. Later revisions may include further batches.
The indexer records its own source hash and the exact archive and review hashes.
Thirteen outcome/review tests cover retained failure examples, repaired-success
semantics, missing verdicts, tampered evidence and review coverage.
