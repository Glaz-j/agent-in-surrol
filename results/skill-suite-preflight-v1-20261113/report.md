# Suite-preserving compiler: native execution validation

The complete audit reconstructs all 90 paid native executions across ten tasks and three original source programs. Each source program uses one compiler-validation scene, shared across the three arms. These paired repetitions are not 90 independent task samples.

| Arm | Completion | Native steps | State queries | Skill-body attempts / returns |
|---|---:|---:|---:|---:|
| original | 30/30 | 2087 | 128 | 0 / 0 |
| generic | 30/30 | 2087 | 210 | 127 / 127 |
| revised | 30/30 | 2087 | 210 | 127 / 127 |

All 30 source-program comparisons preserve exact physical actions and final states against the original. Generic and revised compilation also preserve observation costs, dispatch events and the full fixture memory trace. Both compiled arms add 82 state queries; specialization adds no further query cost.

The same hand-written identity fixture exposes the old specializer syntax defect in 24/30 source programs. It exercises empty required suites after method specialization and local constant folding. It changes memory only, not native action arguments. This validates the compiler revision on these executions; it is not a learned skill or a transfer result.

Total cost: 90 native executions, 6261 simulation steps, 548 state queries, zero model requests and zero invalid executions.

[Complete audit](final-audit.json) · [Frozen protocol](../../runs/skill-suite-preflight-v1-20261113/manifest.json) · [Terminal accounting](../../runs/skill-suite-preflight-v1-20261113/results.json)

Manifest SHA-256: `27604dc3b219d19ad9b4fd7c5f3a3c17c1980af518467fc88849df3519570648`.
Audit SHA-256: `25aff0b2b06ae21a4843555d5a8496445fee8f5106b634a931f1ae9e327f64fa`.
