# Diagnosis learning: search, selection and transfer

| Branch | Search repairs / pairs | Selection successes: original → selected | Final successes / cases | Final repairs / regressions | Stop flags / skipped scheduled pairs |
|---|---:|---:|---:|---:|---:|
| A | 2/12 | 4 → 4 / 6 | 138/160 | 0 / 0 | 2 / 0 |
| B | 2/12 | 4 → 5 / 6 | 142/160 | 4 / 0 | 0 / 0 |
| stack | 2/12 | 4 → 4 / 6 | 138/160 | 0 / 0 | 0 / 0 |
| joint | 3/12 | 4 → 5 / 6 | 138/160 | 0 / 0 | 3 / 0 |
| random | 2/12 | 4 → 4 / 6 | 138/160 | 0 / 0 | 0 / 0 |

- Exploratory post-hoc analysis of the already completed study; no candidate, schedule, selection or held-out outcome is changed.
- Each branch has twelve paired search observations; corresponding branches reuse scene conditions and are not independent statistical samples.
- A and joint allow two pairs per program per stage, matching the minimum of two pairs required for stopping. Stack active stages allow only one pair and reset diagnosis each stage. Every observed stop therefore occurs at a stage endpoint and skips zero scheduled pairs.
- Expected information gain and posterior concentration are conditional on the supplied prediction model. Entropy reduction is not evidence that a physical cause was correctly identified.
- Joint has one more search repair than each other branch, but no additional final evaluation success. The analysis locates where observed gains disappear; it does not identify a unique causal explanation for transfer failure.
- This protocol evaluates experiment selection but does not demonstrate rollout savings from adaptive stopping. A future stopping test would need room beyond the minimum-pair threshold and a separately frozen budget comparison.
