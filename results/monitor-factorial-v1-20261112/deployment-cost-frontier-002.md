# Fixed-distribution monitor: discrete deployment frontiers

| Arm | Completed / attempted | Steps / attempt | Queries / attempt | Model calls / attempt | Tokens / attempt |
|---|---:|---:|---:|---:|---:|
| original | 95/120 | 32.225 | 6.000 | 0.000 | 0.000 |
| seed_fixed | 107/120 | 30.550 | 7.908 | 0.000 | 0.000 |
| A | 107/120 | 30.550 | 7.908 | 0.000 | 0.000 |
| B | 107/120 | 30.550 | 6.158 | 0.000 | 0.000 |
| stack | 107/120 | 30.550 | 6.158 | 0.000 | 0.000 |
| joint | 107/120 | 30.550 | 6.158 | 0.000 | 0.000 |
| threshold | 107/120 | 30.550 | 6.158 | 0.000 | 0.000 |
| periodic | 107/120 | 30.550 | 7.017 | 0.000 | 0.000 |
| direct_replan | 99/120 | 32.742 | 6.725 | 0.300 | 1428.092 |

| Group | Cost dimensions | Nondominated complete-cost arms |
|---|---|---|
| all | steps | A, B, joint, periodic, seed_fixed, stack, threshold |
| all | queries | B, joint, original, stack, threshold |
| all | model_calls | A, B, joint, periodic, seed_fixed, stack, threshold |
| all | tokens | A, B, joint, periodic, seed_fixed, stack, threshold |
| all | joint_resources | B, joint, original, stack, threshold |
| attenuation_strong | steps | A, B, joint, periodic, seed_fixed, stack, threshold |
| attenuation_strong | queries | original, threshold |
| attenuation_strong | model_calls | A, B, joint, periodic, seed_fixed, stack, threshold |
| attenuation_strong | tokens | A, B, joint, periodic, seed_fixed, stack, threshold |
| attenuation_strong | joint_resources | original, threshold |
| clean | steps | A, B, joint, periodic, seed_fixed, stack, threshold |
| clean | queries | B, joint, original, stack |
| clean | model_calls | A, B, joint, periodic, seed_fixed, stack, threshold |
| clean | tokens | A, B, joint, periodic, seed_fixed, stack, threshold |
| clean | joint_resources | B, joint, original, stack |

- Post-hoc discrete frontier over already evaluated methods, not a prospective policy selection or a measured budget sweep. No interpolation or significance claim.
- Each all-group arm contains the same 120 attempts: six manipulation tasks, ten scene seeds, clean and strong conditions. Conditions share scenes and are correlated.
- Failed and invalid attempts remain in completion denominators and measured costs. Costs are per attempted episode, not per successful episode.
- Unknown costs retain their known lower sums but are excluded from the affected frontier; complete-cost dominance is not a conclusion about excluded methods.
- Single-resource frontiers ignore other resource dimensions. The joint-resource frontier requires no worse success and no greater cost in every recorded dimension, with one strict improvement. Exact ties remain.
- Deployment plots exclude development and calibration. Disjoint study costs and historical initialization are separately retained; no equal end-to-end budget or amortized saving is inferred.
- Steps are simulator actions, not elapsed seconds; queries are public-state API observations, not physical camera captures; tokens are usage, not currency.
- These fixed-distribution results do not replace the ongoing expanded adaptive-monitor, held-out perturbation and skill studies.
