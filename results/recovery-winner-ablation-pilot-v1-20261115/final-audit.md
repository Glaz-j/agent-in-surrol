# Fixed-winner recovery ablation

Cohort: pilot. Paid native attempts: 180; model calls: 0.

| Arm | Success / cases | Valid | Steps | Queries | Repair calls | Positive-step repairs |
|---|---:|---:|---:|---:|---:|---:|
| original | 9/18 | 18 | 758 | 120 | 0 | 0 |
| instrumented_original | 9/18 | 18 | 758 | 120 | 0 | 0 |
| actions_only | 15/18 | 18 | 714 | 120 | 0 | 0 |
| recovery_only | 12/18 | 18 | 768 | 217 | 12 | 6 |
| full | 17/18 | 18 | 721 | 201 | 6 | 5 |
| simple | 16/18 | 18 | 759 | 206 | 15 | 15 |
| actions_simple | 17/18 | 18 | 718 | 197 | 7 | 7 |
| full_simple_body | 17/18 | 18 | 716 | 196 | 6 | 5 |
| full_original_layout | 15/18 | 18 | 714 | 166 | 3 | 0 |
| full_uniform_layout | 15/18 | 18 | 716 | 180 | 4 | 1 |

| Paired comparison | Gains | Regressions | Invalid pairs |
|---|---:|---:|---:|
| original -> instrumented_original | 0 | 0 | 0 |
| original -> actions_only | 6 | 0 | 0 |
| original -> recovery_only | 3 | 0 | 0 |
| original -> full | 8 | 0 | 0 |
| original -> simple | 7 | 0 | 0 |
| original -> actions_simple | 8 | 0 | 0 |
| original -> full_simple_body | 8 | 0 | 0 |
| original -> full_original_layout | 6 | 0 | 0 |
| original -> full_uniform_layout | 6 | 0 | 0 |
| instrumented_original -> actions_only | 6 | 0 | 0 |
| actions_only -> full | 2 | 0 | 0 |
| recovery_only -> full | 5 | 0 | 0 |
| simple -> recovery_only | 0 | 4 | 0 |
| actions_simple -> full | 0 | 0 | 0 |
| full_simple_body -> full | 0 | 0 | 0 |
| full_original_layout -> full | 2 | 0 | 0 |
| full_uniform_layout -> full | 2 | 0 | 0 |

post-hoc fixed-program mechanism experiment; historical reproduction and fresh pilot reported separately

Episode-level paired effects; no event-level causal attribution. Zero-step calls are not automatically failures. Exposed historical cases are not fresh confirmation.

Historical winner construction costs are shared, previously recorded costs; these 0-model ablations do not imply free discovery.
