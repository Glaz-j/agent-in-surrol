# Retaining downstream recovery reverses an early intervention's value

All twelve native executions passed the complete audit. The new compiler's
simple-policy reference exactly matches the unchanged simple controller in
physical actions, final state, success, physical steps and public queries on
both exposed development cases. Skipping the selected intervention consumes no
recovery slot; both pair members retain the same declared subsequent policy.

The early simple correction is tested at checkpoint 1 from identical physical
prefixes and public checkpoint states. Its complete-task value depends on which
recovery policy remains available after that point:

| Scene seed | Later recovery | Skip early correction | Apply early correction | Paired utility difference |
|---|---|---|---|---:|
| 1802 | None | Success | Success | -0.010 |
| 1802 | Simple | Success | Success | -0.010 |
| 1803 | None | Failure | Failure | -0.020 |
| 1803 | Simple | Failure | Success | +0.985 |

Utility is success minus 0.005 physical steps minus 0.01 public state queries.
All arms pay for fixed fresh observations at every eligible checkpoint, unlike
the earlier single-probe experiment's otherwise unmonitored transport. Thus
these exact utilities belong to this controlled comparison, not to the older
training records. New labels explicitly bind the prefix and continuation
policies and are rejected by the frozen single-intervention learner.

| Controller | Success / 2 | Physical steps | State queries |
|---|---:|---:|---:|
| Unchanged simple policy | 2 | 84 | 16 |
| New compiler, same simple policy | 2 | 84 | 16 |
| Skip early correction, no later recovery | 1 | 81 | 14 |
| Force early correction, no later recovery | 1 | 83 | 16 |
| Skip early correction, simple later recovery | 1 | 83 | 15 |
| Force early correction, simple later recovery | 2 | 84 | 17 |

This establishes a learning-target mismatch in one already exposed development
scene. It does not establish improvement from a fitted policy, generated code,
feedback, transfer or a new algorithm. The easy scene also retains a negative
label for unnecessary correction. The next fresh-scene experiment must give
the fixed library the same improved labels as the generated library, and
separate changing the continuation target from sampling states after recovery.

Total new cost: 12 native attempts, 499 physical steps, 94 public state queries,
zero model calls, invalid executions or unknown-cost episodes. No final-test
cases were accessed and no previously closed expansion gate was reopened.

See the [complete audit](final-audit.json),
[frozen protocol](../../docs/recovery-continuation-preflight-v1.md),
[runner and auditor](../../scripts/run_recovery_continuation_preflight.py), and
[raw native evidence](../../runs/recovery-continuation-preflight-v1-20261115).
