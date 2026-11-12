# Program–monitor factorial: final descriptive results

six manipulation tasks x ten new scenes x clean/strong disturbance, 120 cases per arm; not the ten-task normal benchmark.

Audited **2139 physical executions**, **67 model requests**, **386,090 known tokens**; 0 invalid executions, 0 requests with unknown token cost.

| Arm | Clean | Strong disturbance | Total | Steps, all episodes | Queries | Deployment model calls | Deployment tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| original | 51/60 | 44/60 | 95/120 | 3867 | 720 | 0 | 0 |
| seed_fixed | 58/60 | 49/60 | 107/120 | 3666 | 949 | 0 | 0 |
| A | 58/60 | 49/60 | 107/120 | 3666 | 949 | 0 | 0 |
| B | 58/60 | 49/60 | 107/120 | 3666 | 739 | 0 | 0 |
| stack | 58/60 | 49/60 | 107/120 | 3666 | 739 | 0 | 0 |
| joint | 58/60 | 49/60 | 107/120 | 3666 | 739 | 0 | 0 |
| threshold | 58/60 | 49/60 | 107/120 | 3666 | 739 | 0 | 0 |
| periodic | 58/60 | 49/60 | 107/120 | 3666 | 842 | 0 | 0 |
| direct_replan | 54/60 | 45/60 | 99/120 | 3929 | 807 | 36 | 171371 |

A: independently searched execution/monitor pair under fixed checks. B: learned allocation on shared initialization. Stack: fit allocation after A selection. Joint: use allocation feedback during candidate search. Seed-fixed: shared initialization with fixed checks.

| Reference → candidate | Repairs | Regressions | Identical physical trajectories | Step difference | Query difference |
|---|---:|---:|---:|---:|---:|
| original → seed_fixed | 13 | 1 | 50/120 | -201 | +229 |
| original → A | 13 | 1 | 50/120 | -201 | +229 |
| original → B | 13 | 1 | 50/120 | -201 | +19 |
| original → stack | 13 | 1 | 50/120 | -201 | +19 |
| original → joint | 13 | 1 | 50/120 | -201 | +19 |
| original → threshold | 13 | 1 | 50/120 | -201 | +19 |
| original → periodic | 13 | 1 | 50/120 | -201 | +122 |
| original → direct_replan | 15 | 11 | 30/120 | +62 | +87 |
| seed_fixed → A | 0 | 0 | 120/120 | +0 | +0 |
| seed_fixed → B | 0 | 0 | 120/120 | +0 | -210 |
| A → stack | 0 | 0 | 120/120 | +0 | -210 |
| B → joint | 0 | 0 | 120/120 | +0 | +0 |
| stack → joint | 0 | 0 | 120/120 | +0 | +0 |
| threshold → joint | 0 | 0 | 120/120 | +0 | +0 |

Search, calibration and deployment costs are separately retained in `final-analysis.json`; all failed attempts are included. Runtime choices and every task/condition row are also retained there.

The relevant contribution test is joint versus independently combined components. Improvements over original code cannot by themselves establish joint-learning benefit.

- All physical attempts and failed completions contribute to cost; no success-only deployment cost claims.
- Shared initialization and model fitting data are reported once physically. Available budgets differ from actual consumed budgets.
- Historical seed-pair generation predates this study and is linked separately; current-study totals do not erase or re-charge that prior acquisition cost.
- Model metadata identifies the requested/reported route, not independent model-engine attestation.
- Summed episode durations are not elapsed campaign time: workers overlap and machine contention is uncontrolled.
- Held-out scenes are learner-held-out; researcher familiarity with the benchmark remains.
- This fixed distribution and candidate grammar do not establish general monitor-search benefit, causal diagnosis, or real-robot safety.
- Adaptive perturbation search, learned placement within full joint search and broader task transfer remain separate outstanding work.
