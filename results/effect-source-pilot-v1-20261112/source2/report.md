# Execution-effect recovery pilot

All scenes are development-exposed. This is a selected three-task pilot, not the full benchmark.

Audited 54/54; errors: 0.

| Method | Success / 9 | Gauze / 3 | NeedlePick / 3 | PegTransfer / 3 | All steps | State queries | Probes | Repairs | Repair steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| p0 | 8 | 3 | 3 | 2 | 330 | 27 | 0 | 0 | 0 |
| recover | 9 | 3 | 3 | 3 | 327 | 91 | 0 | 0 | 0 |
| fusion | 9 | 3 | 3 | 3 | 276 | 90 | 0 | 0 | 0 |
| contact_slow | 7 | 3 | 3 | 1 | 334 | 139 | 0 | 0 | 0 |
| effect | 9 | 3 | 3 | 3 | 327 | 149 | 9 | 0 | 0 |
| effect_fast | 9 | 3 | 3 | 3 | 276 | 147 | 9 | 0 | 0 |

## Paired comparisons

| Candidate / reference | Gains | Regressions | Shared successes | Steps, candidate / reference |
|---|---:|---:|---:|---:|
| effect / recover | 0 | 0 | 9 | 327 / 327 |
| effect_fast / fusion | 0 | 0 | 9 | 276 / 276 |
| effect_fast / contact_slow | 2 | 0 | 7 | 201 / 242 |

Total execution steps: 1870. New model requests/tokens: 0/0.
Historical source-program construction remains charged separately. All attempts use the same 50-step horizon.
Raw traces, implementation identities and process receipts are bound by the audit. No failed attempt is replaced.
