# Compiled candidate preserves clean tasks but does not repair the faults

The [complete audit](final-audit.json) accounts for all 48 planned slots:
**12 native executions**, all runtime-valid, and **36 unsupported slots** from
the frozen proposal/compilation rejections. No rejected proposal was replaced.

| Same generated body | Clean successes | Fault successes | Steps, all six | Queries, all six |
|---|---:|---:|---:|---:|
| Generated applicability | 3/3 | 0/3 | 218 | 103 |
| Fixed regrasp applicability | 3/3 | 0/3 | 218 | 109 |
| Hand-written regrasp+xy comparator | 3/3 | 1/3 | 242 | 111 |

The body targets interrupted open-jaw contact descent. Its generated predicate
never invokes recovery in this cohort. Under the fixed predicate, it is invoked
twice per fault episode but returns without physical repair steps in every
invocation. These are valid abstentions, not rejected API calls. They nevertheless
do not address the observed faults: both variants lose the NeedlePick recovery
provided by the hand-written comparator. A zero-motion invocation is not evidence
of successful recovery or a physical test of the unexecuted multi-step sequence.

All three common clean successes retain 103 steps and 51 public queries, exactly
the hand-written comparator's cost. Lower total cost across failures is not an
efficiency gain. **No candidate passes the transfer expansion gate.**

New native cost: **436 physical steps, 212 public queries, zero model calls**.
Inherited synthesis cost: two model calls, 46,384 tokens. Both generation failures
and the [interface diagnostic](../recovery-grasp-synthesis-v1-20261116/rejection-diagnostic.json)
remain part of the record. This single development iteration does not establish
feedback superiority, independent discovery stability, or transfer.

The next [bounded refinement](../../docs/recovery-grasp-refinement-v1.md) supplies
each branch its own compiler diagnostics. Matched feedback additionally includes
all original and newly executed continuations. The native checker, source code,
physical horizon, two-invocation limit and 14-step repair cap remain unchanged.
