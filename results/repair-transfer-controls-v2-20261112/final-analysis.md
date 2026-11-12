# Whole-program repair and retrieval controls

| Arm | Clean | Strong | Total | Steps | Queries |
|---|---:|---:|---:|---:|---:|
| original | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| A | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| B | 100/100 | 42/60 | 142/160 | 9167 | 880 |
| stack | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| joint | 96/100 | 42/60 | 138/160 | 9179 | 820 |
| random | 96/100 | 42/60 | 138/160 | 9177 | 740 |
| single_trace | 100/100 | 42/60 | 142/160 | 9165 | 920 |
| direct | 96/100 | 42/60 | 138/160 | 9173 | 320 |
| text_guidance | 100/100 | 42/60 | 142/160 | 9156 | 320 |
| code_retrieval | 100/100 | 42/60 | 142/160 | 9165 | 380 |

| New control | Calls | Known tokens | Unchanged AST programs |
|---|---:|---:|---:|
| direct | 4 | 34220 | 0 |
| text_guidance | 4 | 44916 | 0 |
| code_retrieval | 4 | 45884 | 0 |

- New arms each evaluate ten tasks x ten clean scenes plus six manipulation tasks x ten strong scenes (160, not 160 clean cases).
- All twelve requests were fixed before evaluation; no target feedback or runtime model repair is available.
- The original and previous operator arms are revalidated shared evidence, not newly charged executions.
- Equal four-call ceilings across new controls do not equalize tokens, historical memory-acquisition cost or the prior operator search budget.
- Text guidance includes short code patterns; whole-code retrieval uses the same historical examples in a different representation. These are limited adaptations, not full ASPIRE/PyRUA-REAL replications.
- The bank was already known to researchers when this extension was designed; it remains hidden from the model.
- Generation rejection/fallback, task failures and all physical costs remain included. No post-evaluation candidate selection.
