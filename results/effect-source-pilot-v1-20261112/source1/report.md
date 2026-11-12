# Execution-effect recovery pilot

All scenes are development-exposed. This is a selected three-task pilot, not the full benchmark.

Audited 54/54; errors: 0.

| Method | Success / 9 | Gauze / 3 | NeedlePick / 3 | PegTransfer / 3 | All steps | State queries | Probes | Repairs | Repair steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| p0 | 9 | 3 | 3 | 3 | 332 | 30 | 0 | 0 | 0 |
| recover | 9 | 3 | 3 | 3 | 332 | 93 | 0 | 0 | 0 |
| fusion | 9 | 3 | 3 | 3 | 278 | 93 | 0 | 0 | 0 |
| contact_slow | 8 | 3 | 3 | 2 | 333 | 140 | 0 | 0 | 0 |
| effect | 9 | 3 | 3 | 3 | 332 | 150 | 9 | 0 | 0 |
| effect_fast | 9 | 3 | 3 | 3 | 278 | 150 | 9 | 0 | 0 |

## Paired comparisons

| Candidate / reference | Gains | Regressions | Shared successes | Steps, candidate / reference |
|---|---:|---:|---:|---:|
| effect / recover | 0 | 0 | 9 | 332 / 332 |
| effect_fast / fusion | 0 | 0 | 9 | 278 / 278 |
| effect_fast / contact_slow | 1 | 0 | 8 | 239 / 287 |

Total execution steps: 1885. New model requests/tokens: 0/0.
Historical source-program construction remains charged separately. All attempts use the same 50-step horizon.
Raw traces, implementation identities and process receipts are bound by the audit. No failed attempt is replaced.
