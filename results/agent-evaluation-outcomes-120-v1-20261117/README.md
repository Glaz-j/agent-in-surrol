# Observable outcome index: first 120 formal episodes

This index reads the four published formal batch archives, verifies the sealed members used by the index, and links each episode's native verdict, stopping condition and execution events to its raw archive. All 120 currently audited episodes have confirmed native success. They cover five task types (ActiveTrack, ECMReach, MisOrient, NeedleReach and StaticTrack); the ten-task evaluation is incomplete.

Within this snapshot there are no unsuccessful tool turns, no unsuccessful nested primitive calls, and no CaP helper-generation calls. These observations describe these episodes only, not a claim that errors or helper generation are absent from the complete benchmark. The unsuccessful/unknown-outcome review queue is currently empty.

## Contents

- `outcomes.json`: source-bound episode rows, independent terminal signals, event counters, grouped counts, and the cause-review queue.
- `episode_events.csv`: flat episode-level event table.
- [Formal evidence](../agent-evaluation-formal-v1-20261117/progress.md): complete batch archives and audit provenance.

Protocol completion is not physical task success. For example, the retained development CaP/NeedleRegrasp policy returns normally without completing the task, while CodeAct/BiPegTransfer returns a final answer after exhausting the 50-step horizon. Both cases exercise the classifier in tests without entering formal result counts. A physical success followed by a service fault retains both facts. Successful repair after an intermediate error remains a successful episode.

Tool turns contain nested primitive calls, so their error counts and times are reported separately and must not be added as if disjoint. Missing event files are unknown, not zero. Model-written explanations are not used to assign causal labels. Every unsuccessful or unknown case is queued for trace-supported review; `cause_review_complete` stays false until that separate final review is done.

## Rebuild

```bash
python scripts/index_agent_evaluation_outcomes.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases results/agent-evaluation-formal-v1-20261117 \
  --out NEW_OUTCOME_DIRECTORY
python -m unittest tests.test_agent_evaluation_outcomes -v
```

Regeneration after publication of more batches produces a larger index. Five tests cover retained development failures, success with a later infrastructure fault, unknown timeout outcomes, intermediate execution errors, and altered archive-member rejection. The index makes no model or simulator calls and does not change the frozen evaluation.
