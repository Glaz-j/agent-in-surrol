# Outcome index: first 150 audited episodes

This immutable partial-coverage snapshot indexes the five published batches `batch_000_B0` through `batch_004_B0`: 142 native successes and eight tasks incomplete at normal protocol return. The complete evaluation requires 2,700 episodes; this snapshot is not a final ranking.

- [outcomes.json](outcomes.json) contains stopping conditions, execution events, source archive hashes and the list of cases requiring human interpretation.
- [episode_events.csv](episode_events.csv) provides a flat per-episode event table.
- [Manual review of all eight failed cases](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.md) supplies descriptive interpretations separately from machine-observed events. Its [verified JSON](../agent-evaluation-formal-v1-20261117/batches/batch_004_B0/cause-review.json) covers exactly the eight case IDs in this index's review queue.

The index deliberately does not infer or import cause labels. Its `needs_cause_review` and `cause_review_status` fields identify cases routed to that separate review artifact; `cause_review_complete=false` is not a claim that the linked manual artifact is missing. Overall campaign review remains incomplete while formal evaluation is running.

All eight failures have native verdict `false`, normal model-protocol completion and remaining environment steps. No infrastructure failure or unknown native verdict occurs in this snapshot. Do not equate successful code execution with successful robot task completion.

The indexer verifies each inspected archived member against its sealed result. Tool turns and their nested primitive calls overlap: their error counts and elapsed times must not be added together. A primitive reporting `reached=false` is also distinct from a tool exception or a failed episode.

To reproduce, restrict the release input to the first five published batches and run:

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FIRST_FIVE_BATCHES_RELEASE \
  --out NEW_OUTCOME_DIRECTORY
```

Running against a later, larger release creates a different coverage snapshot. No additional model requests or simulator episodes are required to build this index.
