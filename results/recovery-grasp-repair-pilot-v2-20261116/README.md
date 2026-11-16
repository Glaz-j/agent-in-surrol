# Multi-step regrasp restores NeedlePick; transfer failures remain

All **12 attempts** passed both the [native comparison](native-audit.json) and
[strict program-runtime audit](runtime-audit.json): no rejected primitive or
Python-cell calls, exact compiled-source provenance, correct fault actions and
goals, and matching clean/fault prefixes. The [final audit](final-audit.json)
binds both checks and all costs. V1's rejected commands and costs remain separate.

| Control, all three tasks × clean/fault | Clean successes | Fault successes | Steps, all six | Queries, all six |
|---|---:|---:|---:|---:|
| Endpoint continuation (prior) | 3/3 | 0/3 | 223 | 104 |
| Endpoint + fixed xy (prior) | 3/3 | 0/3 | 223 | 104 |
| Multi-step regrasp | 3/3 | 1/3 | 242 | 111 |
| Multi-step regrasp + fixed xy | 3/3 | 1/3 | 242 | 111 |

Each regrasp variant repairs **source-100 NeedlePick under the command fault**,
with no normal-case regressions. It spends ten physical repair steps approaching,
descending, closing and returning to the interrupted target, then completes the
original task in **42/50 steps**. Attachment is observed after the recovery lift
and the actual simulator task succeeds. The original recorded finish text is
not used as task-success evidence.

The three common clean successes retain exactly the baseline's aggregate cost:
103 physical steps and 51 public queries per variant. The table charges failed
episodes too and must not be interpreted as a paired-success speed comparison.

PegTransfer's recovery approaches the object but its three-step descent does
not reach the grasp point; the body returns without closing. Six recovery steps
are spent, and the unchanged suffix fails at 47 steps. In BiPegTransfer, the
donor-arm descent also fails to reach; a later six-step endpoint continuation
spends the second repair slot. Total recovery is 13 steps and the episode reaches
the 50-step horizon without attachment or success. These observed failures
motivate adapting the sequence and applicability to actual geometry and remaining
continuation budget, not declaring reattachment or a reached tip a task solution.

New cost: **12 attempts, 484 physical steps, 222 public queries, zero model calls**.
The previous invalid v1 adds 12 attempts, 434 steps and 196 queries; original
qualification and fixed controls are also additional. No failed attempt is
replaced or omitted. [All raw evidence](../../runs/recovery-grasp-repair-pilot-v2-20261116)
and [prospective protocol](../../docs/recovery-grasp-repair-pilot-v2.md).

The later [motion-frame diagnostic](motion-frame-diagnostic.json) binds all 38
single-arm moves across the six regrasp+xy cases to the original native audit.
PegTransfer's failed descent ends only 0.249 mm from the requested contact point;
the body exits on `reached=False` before closing. BiPegTransfer has a different
issue: during its 23–27 approach the grasp point moves by approximately
(3.278, 7.014, -9.104) mm. The tip reaches the old commanded waypoint to 0.016 mm,
yet remains 16.987 mm from the current grasp point. The next descent ends
4.898 mm from the live grasp point with substantial orientation error. Thus
“not reached” does not explain both failures at the same geometric scale, and
reaching a stale waypoint does not establish contact readiness. These are
descriptive measurements; changing tolerance, tracking or budget still requires
paired execution. The diagnostic adds no native attempt or model call.

This is a hand-written comparator on six exposed development cases, not an
automatically discovered method or transfer result. The next
[paired-feedback synthesis study](../../docs/recovery-grasp-synthesis-v1.md)
generates local repair bodies and predicates, with a no-outcome branch and
fixed-versus-generated predicate ablations planned for every candidate.
