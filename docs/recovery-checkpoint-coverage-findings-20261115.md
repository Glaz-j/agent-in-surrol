# Exhaustive fixed-layout recovery checkpoint findings

All **94 new native attempts** passed the [complete audit](../results/recovery-checkpoint-coverage-v1-20261115/final-audit.json), including actual runtime dispatch, paired checkpoint state, exact physical prefix, whole source continuation and immutable budget accounting. Cost: **3,904 physical steps, 923 state queries, zero model requests**. No attempts or labels were excluded.

The [frozen protocol](recovery-checkpoint-coverage-v1.md) covers all nine historical warm development cases of the unchanged winner, including successful controls. There are 39 eligible point/case pairs in this compiled layout: each receives one check and one direct repair; 16 two-arm points also receive one refresh. Each episode intervenes once, then continues the original remaining source without further intervention under the shared 50-step horizon.

| Action | Attempts | Success gains | Success regressions | Positive utility | Negative utility |
|---|---:|---:|---:|---:|---:|
| Check | 39 | 3 | 0 | 3 | 36 |
| Direct repair | 39 | 3 | 0 | 3 | 36 |
| Refresh | 16 | 2 | 0 | 2 | 14 |
| Total | 94 | 8 | 0 | 8 | 86 |

All eight gains occur in the **same three point/case pairs**, not eight independent scenes. All other attempts have unchanged final success and negative utility under the existing action/query cost formula. Negative utility here does not mean a new task failure.

| Case | Useful checkpoint | Useful actions | No intervention | With the listed single intervention |
|---|---:|---|---|---|
| NeedlePick, scene 1300, mixed | 1 | check, repair | failure | success |
| BiPegTransfer, scene 1300, strong | 2 | check, repair, refresh | failure | success |
| BiPegTransfer, scene 1300, mixed | 2 | check, repair, refresh | failure | success |

These are the sites found by the earlier targeted diagnostic. The exhaustive study includes all reachable eligible points of all nine cases and finds no additional beneficial single interventions. The two BiPegTransfer rows share one initial scene; this table represents two task/initial-scene clusters.

## What the old sampler missed

The historical subset contains 42 point/action pairs; **none** gains success or positive utility. The other 52 pairs contain all eight positive labels. Among the latter, three low-budget attempts at one point with fewer than six steps remaining provide no gain. In these data, the positive-label omission comes from location selection, not from dropping the low-budget point.

The exhaustive bank costs more than the old subset. This result identifies a sampling failure; it does not establish an equal-budget acquisition advantage. The separate fixed candidate pool and independent-search controls remain necessary.

## Remaining behavioral failure

Five of nine controls already succeed and none is made to fail by an isolated intervention. Three failed controls can be recovered at the sites above. The remaining failed control, **PegTransfer scene 1300 under mixed disturbance**, remains failed in all ten tested point/action combinations, covering five eligible checkpoints. Its best utility difference is -0.01.

This case motivates testing new recovery behavior. It does not prove that every possible multi-intervention schedule or alternative checkpoint layout with the old body would fail: the experiment evaluates single interventions in one fixed compiled layout.

## Consequences for the joint prototype

The data support separating two development situations: a useful existing behavior was never sampled at its effective state, versus no tested existing single intervention recovered a case. The joint loop should improve coverage in the first situation and test newly generated behavior in the second, then learn its applicability and validate repeated deployment on separate scenes.

The [joint prototype](recovery-joint-design-v1.md) binds every learned applicability model to the exact recovery body. Its training contract requires an unconditional fresh-state check (`monitor=True`) followed by an unmonitored continuation. This historical bank retains its original monitor, so its check labels cannot be silently reused as unconditional labels for a changed body. The prototype's tree is a baseline component, not an evaluated contribution.

The nine cases are exposed development evidence from three task/initial-scene clusters. New search repetitions, withheld-program transfer and the final fresh 10-task × 10-scene evaluation remain pending.
