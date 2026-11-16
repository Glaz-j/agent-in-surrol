# Complete refined-recovery comparison with a stronger simple control

All controller rows refer to the same six exposed development cases: three tasks, each clean and disturbed.

| Controller | Clean | Fault | Steps, all six | Queries, all six |
|---|---:|---:|---:|---:|
| Fixed regrasp, 0.5 mm contact tolerance + xy | 3/3 | 2/3 | 241 | 112 |
| matched-0-generated | 3/3 | 1/3 | 237 | 112 |
| matched-0-fixed | 3/3 | 1/3 | 237 | 114 |
| matched-1-generated | 3/3 | 0/3 | 224 | 106 |
| matched-1-fixed | 3/3 | 0/3 | 224 | 111 |
| unfed-0-generated | 3/3 | 1/3 | 240 | 113 |
| unfed-0-fixed | 3/3 | 1/3 | 240 | 115 |
| unfed-1-generated | 3/3 | 0/3 | 218 | 103 |
| unfed-1-fixed | 3/3 | 0/3 | 218 | 109 |

Total episode costs include failures and are accounting, not an efficiency claim.

| Controller | Common successes | Paired steps: candidate / control | Paired queries: candidate / control | Added completions | Regressions |
|---|---:|---:|---:|---:|---:|
| matched-0-generated | 4 | 145 / 145 | 66 / 65 | 0 | 1 |
| matched-0-fixed | 4 | 145 / 145 | 66 / 65 | 0 | 1 |
| matched-1-generated | 3 | 103 / 103 | 51 / 51 | 0 | 2 |
| matched-1-fixed | 3 | 103 / 103 | 51 / 51 | 0 | 2 |
| unfed-0-generated | 4 | 146 / 145 | 66 / 65 | 0 | 1 |
| unfed-0-fixed | 4 | 146 / 145 | 66 / 65 | 0 | 1 |
| unfed-1-generated | 3 | 103 / 103 | 51 / 51 | 0 | 2 |
| unfed-1-fixed | 3 | 103 / 103 | 51 / 51 | 0 | 2 |

Original development gate: no candidate.

Candidates additionally exceeding the tolerance control: none.

The JSON comparison retains every case, validity label, recovery interval, observed attachment transition, cost and trajectory-equality check. Physical-call boundary observations do not describe every simulator substep.

This is one adaptive development chain, not independent synthesis stability or source transfer. Neither passing a gate nor using execution feedback proves novelty or feedback necessity.
