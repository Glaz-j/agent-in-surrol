# Reachability-aware native compiler validation

The [independent audit](final-audit.json) passes: 90 valid native executions,
zero invalid executions and zero model requests. All 30 source-program cases
preserve physical behavior across the original, generic and revised arms.

| Arm | Episodes | Task successes | Environment steps | State queries | Body attempts / returns |
|---|---:|---:|---:|---:|---:|
| Original | 30 | 28 | 2,154 | 128 | 0 / 0 |
| Generic skill runtime | 30 | 28 | 2,154 | 210 | 121 / 121 |
| Reachability-aware runtime | 30 | 28 | 2,154 | 210 | 121 / 121 |

The cases cover ten SurRoL tasks and three source programs per task, each at
scene seed 1450. NeedlePick source 1 and MisOrient source 2 fail in every arm;
these failures remain in the denominator. This is a compiler validation bank,
not the ten-scene-per-task learned-policy benchmark.

The two compiled arms share an identity fixture that exercises early returns,
method-dependent suites and a guard excluding paired movement. All 30 emitted
programs remove the fixture's unreachable tail. Six source programs additionally
retain evaluation of a paired-call guard while omitting its inapplicable body.
Actions, final states, successes and step counts match the original exactly;
dispatch events, memory traces and query counts match between compiled arms.
The extra group-entry queries are retained and paid.

All attempts total **6,462 environment steps and 548 state queries**. No learned
candidate is evaluated here. The separate exposed-proposal diagnostics establish
static validation improvements, not physical skill or transfer improvements.

Manifest: `b0c996aea4fa8204bb3ab72660a22e6afc3a9a5e0121811e76fbf6a663cbb561`.
Results file SHA-256: `b749eab385877e41a8fb3421bd7ff6ba64e19c19b1433937a6308cbffed5247b`.
Auditor SHA-256: `57bb32cec92d5668598e3f004864c1f69d9d314cd3d8c6dbb8bfc109790617b9`.
