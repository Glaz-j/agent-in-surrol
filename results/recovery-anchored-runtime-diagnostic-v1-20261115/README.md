# Context-support correction: native diagnostic

The frozen six-episode diagnostic completed with six valid executions and no
model requests. All 24 recorded trigger decisions agree with the independent
selector reconstruction. Each episode used one two-step recovery at the final
delivery checkpoint. The corrected fixed and generated libraries exactly match
simple recovery's physical actions and final states in both cases.

| Controller | Successes / cases | Physical steps | State queries |
|---|---:|---:|---:|
| Simple recovery | 2/2 | 79 | 16 |
| Context-supported fixed library | 2/2 | 79 | 16 |
| Context-supported generated library | 2/2 | 79 | 16 |

Total new cost: 6 native attempts, 237 physical steps, 48 state queries, zero
model attempts/tokens. Previous training and code-generation costs are reused,
not made free; the initial generation cost was 36,261 reported tokens and the
four-body pilot collected 196 native training attempts. Its complete separate
audit is still pending while its screening runs.

These are the two previously exposed calibration failures (source 0, scene
1733, clean and strong), selected for a mechanism regression check. They are
not six independent scenes or a fresh transfer evaluation. This repairs the
missed final-delivery intervention; it establishes no advantage over simple
recovery or benefit from generated bodies. The one-positive-scene regrasp body
remains ineligible under the unchanged two-positive-cluster requirement.

The module's six targeted tests passed in the original WSL fitting environment.
Windows Python 3.12 was rejected by exact stored-model reconstruction because
floating-point tree aggregates differed; the equality check was not relaxed.

See [the native audit](final-audit.json), [the frozen protocol](../../docs/recovery-anchored-context-v1.md),
and [the runner and auditor](../../scripts/check_recovery_anchored_runtime.py).
