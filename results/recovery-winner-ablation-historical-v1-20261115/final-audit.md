# Fixed-winner recovery ablation

Cohort: historical. Paid native attempts: 2200; model calls: 0.

| Arm | Success / cases | Valid | Steps | Queries | Repair calls | Positive-step repairs |
|---|---:|---:|---:|---:|---:|---:|
| original | 160/220 | 220 | 11226 | 1080 | 0 | 0 |
| instrumented_original | 160/220 | 220 | 11226 | 1080 | 0 | 0 |
| actions_only | 180/220 | 220 | 11067 | 1080 | 0 | 0 |
| recovery_only | 195/220 | 220 | 11280 | 1831 | 72 | 41 |
| full | 210/220 | 220 | 11073 | 1778 | 48 | 39 |
| simple | 211/220 | 220 | 11381 | 1773 | 106 | 106 |
| actions_simple | 215/220 | 220 | 11159 | 1753 | 81 | 81 |
| full_simple_body | 210/220 | 220 | 11082 | 1728 | 48 | 44 |
| full_original_layout | 180/220 | 220 | 11067 | 1510 | 35 | 0 |
| full_uniform_layout | 200/220 | 220 | 11097 | 1610 | 40 | 25 |

| Paired comparison | Gains | Regressions | Invalid pairs |
|---|---:|---:|---:|
| original -> instrumented_original | 0 | 0 | 0 |
| original -> actions_only | 20 | 0 | 0 |
| original -> recovery_only | 35 | 0 | 0 |
| original -> full | 50 | 0 | 0 |
| original -> simple | 51 | 0 | 0 |
| original -> actions_simple | 55 | 0 | 0 |
| original -> full_simple_body | 50 | 0 | 0 |
| original -> full_original_layout | 20 | 0 | 0 |
| original -> full_uniform_layout | 40 | 0 | 0 |
| instrumented_original -> actions_only | 20 | 0 | 0 |
| actions_only -> full | 30 | 0 | 0 |
| recovery_only -> full | 16 | 1 | 0 |
| simple -> recovery_only | 0 | 16 | 0 |
| actions_simple -> full | 0 | 5 | 0 |
| full_simple_body -> full | 0 | 0 | 0 |
| full_original_layout -> full | 30 | 0 | 0 |
| full_uniform_layout -> full | 10 | 0 | 0 |

post-hoc fixed-program mechanism experiment; historical reproduction and fresh pilot reported separately

Episode-level paired effects; no event-level causal attribution. Zero-step calls are not automatically failures. Exposed historical cases are not fresh confirmation.

Historical winner construction costs are shared, previously recorded costs; these 0-model ablations do not imply free discovery.
