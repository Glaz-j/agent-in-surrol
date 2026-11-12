# Execution-effect recovery pilot

All scenes are development-exposed. This is a selected three-task pilot, not the full benchmark.

Audited 18/18; errors: 0.

| Method | Success / 3 | Gauze / 1 | NeedlePick / 1 | PegTransfer / 1 | All steps | State queries | Probes | Repairs | Repair steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| p0 | 2 | 1 | 1 | 0 | 117 | 10 | 0 | 0 | 0 |
| recover | 3 | 1 | 1 | 1 | 115 | 32 | 0 | 0 | 0 |
| fusion | 2 | 0 | 1 | 1 | 97 | 34 | 0 | 0 | 0 |
| contact_slow | 2 | 1 | 1 | 0 | 113 | 48 | 0 | 0 | 0 |
| effect | 3 | 1 | 1 | 1 | 115 | 52 | 3 | 0 | 0 |
| effect_fast | 3 | 1 | 1 | 1 | 109 | 54 | 3 | 1 | 9 |

## Paired comparisons

| Candidate / reference | Gains | Regressions | Shared successes | Steps, candidate / reference |
|---|---:|---:|---:|---:|
| effect / recover | 0 | 0 | 3 | 115 / 115 |
| effect_fast / fusion | 1 | 0 | 2 | 67 / 67 |
| effect_fast / contact_slow | 1 | 0 | 2 | 70 / 68 |

Total execution steps: 666. New model requests/tokens: 0/0.
Historical source-program construction remains charged separately. All attempts use the same 50-step horizon.
Raw traces, implementation identities and process receipts are bound by the audit. No failed attempt is replaced.
