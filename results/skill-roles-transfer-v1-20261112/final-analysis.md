# Conditional skill transfer through API-role interfaces

Audited 82 executions and 1 Astra request(s), 15,974 tokens. Selected: `transport_reserve_settle_speed`.

| Arm | Completed | All steps | Queries | Modified-body invocations | Cases with modified bodies |
|---|---:|---:|---:|---:|---:|
| original | 30/32 | 1808 | 148 | 0 | 0 |
| selected | 30/32 | 1807 | 366 | 140 | 24 |

Paired against original: 0 repairs, 0 regressions; 30 identical action/final-state trajectories.

- Modified-body invocations establish actual execution of a replacement, not that its conditional repair branch changed actions.
- Paired physical trajectories and completion changes are reported separately from matching and code coverage.
- Two evaluation scenes per task/condition are a development pilot, not the complete ten-scenes-per-task benchmark.
- One proposal supplies two alternatives; only six separate cases select a version. All unsuccessful trials and observations count toward cost.
- Atomic public-API abstraction is fixed in this pilot. Learned structure, independently fitted A/B/stack/joint, competence routing and task orders remain required.
