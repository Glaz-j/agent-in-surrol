# Recovery continuation costs after the complete distribution screen

This is a post-execution descriptive analysis of all 48 direct-regrasp cases,
including all 35 successes and 13 failures. It adds no model or robot execution.
The source audit and all 6,280 raw input hashes must verify before analysis.

The [machine-readable report](../results/recovery-failure-distribution-v1-20261116/continuation-costs.json)
separates source physical calls from positively acting recovery calls using the
audited physical witnesses. It counts the shared two-arm clock once and retains
all repair continuations, including those with no observed attachment gain.
Four tests cover shared-clock accounting, wrong-arm prefix rejection, clean
repair costs at the comparison boundary, and overlapping witness rejection.

## What changed our next experiment

All 13 failures reach the original 50-step horizon; four gain attachment during
repair. For these four, the following costs are directly observed:

| Source / task / scene / condition | Attachment-gaining repair ends | Remaining steps | Observed clean suffix at the corresponding source boundary |
|---|---:|---:|---:|
| 100 / PegTransfer / 52000 / fault30 | 44 | 6 | 13 |
| 101 / PegTransfer / 52000 / fault30 | 44 | 6 | 13 |
| 101 / BiPegTransfer / 52000 / fault14 | 27 | 23 | 32 |
| 101 / BiPegTransfer / 52001 / fault14 | 30 | 20 | 32 |

Both single-arm cases spend their final six steps transporting the held object;
release is not reached. In the two bimanual cases, a subsequent six-step repair
move preserves holding but moves the tip only about 0.0045 mm and 0 mm net,
respectively. Their original continuation still has receiving-arm approach,
grasp, donor release, retreat, delivery and release work.

Clean suffix costs are paired descriptive references, **not minimum necessary
costs**. The match checks primitive/arm order, not equality of post-recovery
states or targets. A 50-step failure does not establish that more time alone
would solve the task. Small net tip displacement also does not establish an
unproductive action: orientation, jaw contact or settling can matter.

## Concrete next capability check

Before another body-only synthesis round, test whether an interruptible motion
interface can recover useful budget while preserving the native API contract.
The present wrapper observes only after a complete source `move_to`; new local
repair code cannot reclaim steps already spent inside that call. A future
generated program should be able to decide, from measured progress and public
state, whether to continue a primitive, repair, or yield to the source suffix.

This interface is a candidate search-space extension, not a novelty claim.
Include a fixed stagnation-aware rule as a comparator; do not credit generated
code with benefits that this simple rule explains. Runtime implementation must
first establish action/state/outcome/cost parity when interruption is disabled,
including defaults for orientation, simultaneous-arm semantics and aggregate
Move returns. Reject unsupported cases explicitly rather than silently changing
their semantics. Extra public observations are charged.

Only after parity can a frozen experiment compare unchanged fixed regrasp with
the fixed progress rule and generated interruption/recovery decisions under the
same 50-step horizon and native speed cap. Keep the full development case grid,
normal regressions, inactive faults and rejected candidates. Do not use host
fault times, private workspace bounds, task identity or evaluator success as
controller inputs. Do not extend the horizon to produce a claimed recovery gain.

If the fixed progress rule absorbs the improvement, retain it as a stronger
baseline and require new synthesis to exceed it on unseen source programs.
Independent-search stability, the reserved ten-task by ten-scene final test,
and the second-environment evaluation remain outstanding. No new execution
budget or learned-method admission is established by this analysis document.

Reproduce with:

```powershell
python -m unittest tests.test_recovery_continuation_costs
python scripts/analyze_recovery_continuation_costs.py --out NEW_OUTPUT_PATH.json
```
