# Execution-effect recovery pilot

All scenes are development-exposed. This is a selected three-task pilot, not the full benchmark.

Audited 54/54; errors: 0.

| Method | Success / 9 | Gauze / 3 | NeedlePick / 3 | PegTransfer / 3 | All steps | State queries | Probes | Repairs | Repair steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| p0 | 8 | 3 | 3 | 2 | 334 | 30 | 0 | 0 | 0 |
| recover | 9 | 3 | 3 | 3 | 333 | 94 | 0 | 0 | 0 |
| fusion | 9 | 3 | 3 | 3 | 275 | 94 | 0 | 0 | 0 |
| contact_slow | 7 | 3 | 3 | 1 | 332 | 142 | 0 | 0 | 0 |
| effect | 9 | 3 | 3 | 3 | 333 | 152 | 9 | 0 | 0 |
| effect_fast | 9 | 3 | 3 | 3 | 275 | 152 | 9 | 0 | 0 |

## Paired comparisons

| Candidate / reference | Gains | Regressions | Shared successes | Steps, candidate / reference |
|---|---:|---:|---:|---:|
| effect / recover | 0 | 0 | 9 | 333 / 333 |
| effect_fast / fusion | 0 | 0 | 9 | 275 / 275 |
| effect_fast / contact_slow | 2 | 0 | 7 | 200 / 242 |

Total execution steps: 1882. New model requests/tokens: 0/0.
Historical source-program construction remains charged separately. All attempts use the same 50-step horizon.
Raw traces, implementation identities and process receipts are bound by the audit. No failed attempt is replaced.
