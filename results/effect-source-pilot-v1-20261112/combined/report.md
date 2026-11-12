# Three-source recovery pilot

Three tasks × three scene seeds per source and method. All scenes are development-exposed.
Source zero reuses 54 previous episodes; sources one and two add 108 episodes. The selected failure diagnostic is excluded.

| Source | Original | Recovery | Speed + recovery | Closed-motion cap | Effect recovery | Effect + speed |
|---|---:|---:|---:|---:|---:|---:|
| 0 | 8/9 | 9/9 | 9/9 | 7/9 | 9/9 | 9/9 |
| 1 | 9/9 | 9/9 | 9/9 | 8/9 | 9/9 | 9/9 |
| 2 | 8/9 | 9/9 | 9/9 | 7/9 | 9/9 | 9/9 |

## Declared advancement gate

**NOT PASSED: do not launch the full benchmark**

- zero_paired_regressions_vs_recover_in_each_source: True
- zero_paired_regressions_vs_fusion_in_each_source: True
- at_least_one_gain_vs_fusion_outside_selected_diagnostic: False
- shared_success_steps_no_higher_than_recover_in_each_source: True
- all_audits_complete: True

## Effect + speed compared with recovery

| Source | Shared successes | Steps, new / recovery | Queries, new / recovery, all attempts |
|---|---:|---:|---:|
| 0 | 9 | 275 / 333 | 152 / 94 |
| 1 | 9 | 278 / 332 | 150 / 93 |
| 2 | 9 | 276 / 327 | 147 / 91 |

New physical steps: 3755; public queries: 1299; model calls/tokens: 0/0.
Every arm retains the original 50-step horizon. No statistical guarantee is inferred from this small pilot.
The machine-readable report retains all paired gains/regressions by source. Source construction remains charged in the historical ledger.
