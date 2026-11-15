# Refined recovery bodies do not improve the fixed library in this prefix

All 328 native executions passed the complete audit: 256 training executions
and 72 development-validation executions. Every candidate received its own
fresh paired training evidence. All eight body fits were complete.

| Controller | Success / 12 | Physical steps | State queries |
|---|---:|---:|---:|
| Original | 2 | 542 | 80 |
| Simple recovery | 9 | 534 | 131 |
| Learned fixed library | 10 | 529 | 130 |
| Initial generated library | 10 | 529 | 130 |
| Matched-feedback refined library | 10 | 529 | 130 |
| No-new-feedback refined library | 10 | 529 | 130 |

These twelve cases are development validation under strong and mixed
perturbations, not the separate 100-case normal-scene benchmark. The three
generated-library controllers have identical physical actions to the fixed
library in all twelve cases. Each learned library executes six positive-step
recoveries, all using `fixed_simple`; none executes a generated body. The one
additional success over simple recovery is therefore a fixed-library selection
gain, not a generated-code capability gain.

Neither refined library passes the frozen expansion gate. The remaining eight
training seeds, calibration set and final screening set were not executed for
this version. The implemented extension runner remains closed to these results.

The prefix costs 14,586 physical steps and 3,058 public state queries, with zero
invalid executions, unknown-cost episodes or new model requests. Prior initial
and refinement generation costs are additional and bound in the complete audit;
this is not a zero-cost discovery method.

The [mechanism analysis](mechanism-001.json) separates local checkpoint gains
from complete-task gains and reports state changes induced by earlier recovery.
The separate [16-execution sequential diagnostic](../recovery-sequence-diagnostic-v1-20261115/README.md)
shows one exposed development case in which two simple interventions together
succeed although either alone fails. It motivates evaluating an intervention
with the actual downstream recovery policy retained. It establishes neither
generated-code superiority nor transfer, and does not override this closed gate.

See the [complete audit](final-audit.json),
[frozen protocol](../../docs/recovery-refined-body-study-v1.md), and
[native raw evidence](../../runs/recovery-refined-body-prefix-v1-20261115).
