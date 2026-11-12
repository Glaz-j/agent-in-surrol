# Active diagnosis and repair-operator evolution: factorial results

Audited 1306 native executions and 12 Astra requests, 271,173 known tokens. Invalid executions: 0; unknown token attempts: 0.

| Arm | Clean | Strong | Total | All steps | Queries |
|---|---:|---:|---:|---:|---:|
| original | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| A | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| B | 100/100 | 42/60 | 142/160 | 9167 | 880 |
| stack | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| joint | 96/100 | 42/60 | 138/160 | 9179 | 820 |
| random | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| single_trace | 100/100 | 42/60 | 142/160 | 9165 | 920 |

A: active diagnosis with the initial operator library. B: passive operator evolution. Stack: evolve then freeze before active diagnosis. Joint: alternate evolution and active diagnosis. Random: random experiments with the initial library. Single-trace: pre-experiment prediction within that library.

| Reference → candidate | Repairs | Regressions | Identical physical trajectories | Step difference | Query difference |
|---|---:|---:|---:|---:|---:|
| original → A | 0 | 0 | 160/160 | +0 | +0 |
| original → B | 4 | 0 | 152/160 | -10 | +140 |
| original → stack | 0 | 0 | 160/160 | +0 | +0 |
| original → joint | 0 | 0 | 156/160 | +2 | +80 |
| original → random | 0 | 0 | 160/160 | +0 | +0 |
| original → single_trace | 4 | 0 | 156/160 | -12 | +180 |
| random → A | 0 | 0 | 160/160 | +0 | +0 |
| single_trace → A | 0 | 4 | 156/160 | +12 | -180 |
| A → joint | 0 | 0 | 156/160 | +2 | +80 |
| B → joint | 0 | 4 | 156/160 | +12 | -60 |
| stack → joint | 0 | 0 | 156/160 | +2 | +80 |

All task/condition rows, transfer groups, selections and separate search/selection/evaluation costs are retained in `final-analysis.json`.

- Each arm has ten tasks by ten clean scenes, plus six manipulation tasks by ten strong-disturbance scenes.
- Failures remain in all cost denominators. Equal available budget ceilings are not equal consumed costs.
- Single-trace control predicts a choice from the shared fixed operator library; it is not unrestricted generative program repair.
- Training-task transfer uses new source programs; learner-new tasks do not erase researcher exposure to SurRoL.
- The shared historical operator library and historical feedback have prior acquisition costs outside this campaign.
- Direct unrestricted repair and text/full-code retrieval controls are still required; this factorial does not close the whole study.
- Exact AST call-rewrite grammar and finite interventions limit generality; posterior attribution is conditional on model predictions.
