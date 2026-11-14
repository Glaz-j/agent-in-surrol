# Continual V4: why no skill update was retained

All 27 audited stage checkpoints retain the original deployment plan; no update is accepted. The table distinguishes proposal validity from selection and calibration.

| Branch | Valid proposals | Invalid proposals | Provider errors | Calibration rejections | Known tokens | Unknown-token requests |
|---|---:|---:|---:|---:|---:|---:|
| joint | 8 | 1 | 0 | 0 | 190,750 | 0 |
| fixed | 7 | 0 | 2 | 0 | 144,864 | 2 |
| single | 7 | 0 | 2 | 2 | 143,228 | 2 |

Calibration decisions:

| Stage | Incumbent successes | Proposed successes | Incumbent cost | Proposed cost | Old-task regressions | New-task regressions |
|---|---:|---:|---:|---:|---:|---:|
| order0/single/stage2 | 11/12 | 11/12 | 2.505 | 3.475 | 0 | 0 |
| order1/single/stage0 | 3/4 | 3/4 | 0.935 | 1.325 | 0 | 0 |

Cost is the frozen selection rule's resource-cost score, not currency. These paired calibration observations are not a population safety guarantee.

All checkpoint hashes are bound to the [complete audit](calibration-closure-audit-001.json); model costs reconcile with the [final analysis](calibration-closure-analysis-002.md). [The JSON explanation](rejection-explanation-001.json) retains the full validation feedback, stage decisions and calibration records.

Failed and invalid requests remain charged. This explanation adds no simulator or model executions.
