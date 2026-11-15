# Exact recovery-body pilot

Initial exact-body learning and cross-program screening, not a complete iterative synthesis algorithm or final benchmark.

| Screening arm | Successes | Valid / cases | Steps | Queries |
|---|---:|---:|---:|---:|
| original | 50 | 66/66 | 3347 | 324 |
| actions_simple | 65 | 66/66 | 3333 | 528 |
| historical_full | 65 | 66/66 | 3293 | 531 |
| fixed_library_learned | 61 | 66/66 | 3317 | 519 |
| generated_fixed | 65 | 66/66 | 3290 | 518 |
| joint_learned | 61 | 66/66 | 3317 | 519 |

All normal, strong and novel conditions are separated in the JSON audit. This 66-case screening is not the fresh final 10-task by 10-scene benchmark.

Any baseline fallback is explicitly recorded in learned_dispositions. Pilot collection costs and the shared initial Astra generation cost are additional to deployment cost.
