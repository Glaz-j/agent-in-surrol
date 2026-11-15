# Shared-prefix diagnostic passes; scheduled fixed recovery solves all six shifted scenes

All **36 new native executions** are valid. Every new control matches the
original physical action prefix before step 6, starts from the same complete
scene and has a verified zero/nonzero displacement event. The full frozen audit
reports `mechanism_comparison_valid=true`. Instrumented/native parity is reused
from the preceding published study, with its audit explicitly bound.

| Controller | Clean success / 6 | Shifted success / 6 | Clean steps / queries | Shifted steps / queries |
|---|---:|---:|---:|---:|
| Original, reused | 4 | 1 | 231 / 40 | 248 / 40 |
| Simple endpoint continuation, reused | 6 | 2 | 232 / 71 | 250 / 72 |
| All-binding refresh after step 6 | 3 | 3 | 255 / 66 | 256 / 66 |
| Open-jaw refresh after step 6 | 4 | 4 | 231 / 50 | 237 / 50 |
| Open-jaw refresh after step 6 plus simple continuation | 6 | 6 | 232 / 81 | 238 / 81 |

The fixed combination gains four shifted successes over simple continuation
with no regression in this cohort. It uses twelve fewer physical steps and
nine more public queries across the six shifted scenes. On clean scenes it
matches simple recovery's successes and step count but uses ten more queries.
Neither comparison establishes dominance on every cost axis.

## Interpretation and limits

The follow-up preserves the previous failed mechanism audit rather than
overwriting it. Its only new compiler operation delays the existing refresh
recipes until the public execution clock reaches six. Source motion expressions,
endpoint continuation, native horizons and the physical disturbance remain
unchanged. This removes the measured pre-injection action difference.

The activation time was deliberately chosen for this diagnostic and coincides
with the known disturbance schedule. **This is not an adaptive fault detector,
a learned applicability boundary, a new generated recovery or a deployment
result.** Both seeds and all three programs were already exposed development
data. The normal 100-case benchmark and held-out transfer were not run here.

The shifted BiPegTransfer case `p2-s1802`, which defeated every unscheduled
control in the previous study, now succeeds with fixed open-jaw refresh, with
or without endpoint continuation. Its prior failure therefore does not prove
that a newly synthesized multi-step skill is necessary. Intervention timing
must remain a strong comparator in subsequent work.

Unconditional refresh still regresses on one original clean success. The
fixed open-jaw guard avoids that regression, but alone does not recover all
cases solved by simple endpoint continuation. These observations support
studying how refresh and physical continuation interact; they do not establish
the generality or novelty of the hand-written rules.

The next generated-body study needs a fair fixed baseline, complete paired
continuations and actual new-body execution. It should not tune against a
single exposed failure or present this scheduled diagnostic as a learned
algorithm. A separate compiler interface now supports such paired probes;
native parity of that interface still requires its own preflight.

## Cost and evidence

New cost: **36 native attempts, 1,449 physical steps, 394 public queries and
zero model calls**. No retries, invalid executions or nonapplied injections
occurred. The previous 18 physical-preflight attempts and 72 control attempts
remain additional costs; original/simple episodes are reused, not newly run.
Historical code discovery costs also remain additional.

See the [complete audit](final-audit.json),
[frozen follow-up protocol](../../docs/recovery-rebinding-prefix-v1.md),
[raw executions](../../runs/recovery-rebinding-prefix-v1-20261116),
[preceding failed mechanism comparison](../recovery-rebinding-controls-v1-20261116/README.md),
and [paired recovery interface](../../docs/recovery-refresh-learning-interface-v1.md).
