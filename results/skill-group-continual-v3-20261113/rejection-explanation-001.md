# Continual V3: why no skill update was retained

All 27 audited stage checkpoints retain the original deployment plan; no update is accepted. The table distinguishes proposal validity from selection and calibration.

| Branch | Valid proposals | Invalid proposals | Provider errors | Calibration rejections | Known tokens | Unknown-token requests |
|---|---:|---:|---:|---:|---:|---:|
| joint | 5 | 4 | 0 | 0 | 186,770 | 0 |
| fixed | 5 | 4 | 0 | 2 | 186,636 | 0 |
| single | 4 | 4 | 1 | 1 | 166,899 | 1 |

Calibration decisions:

| Stage | Incumbent successes | Proposed successes | Incumbent cost | Proposed cost | Old-task regressions | New-task regressions |
|---|---:|---:|---:|---:|---:|---:|
| order0/fixed/stage1 | 7/8 | 7/8 | 1.42 | 1.74 | 0 | 0 |
| order0/fixed/stage2 | 11/12 | 11/12 | 2.505 | 3.23 | 0 | 0 |
| order0/single/stage2 | 11/12 | 11/12 | 2.505 | 3.435 | 0 | 0 |

Cost is the frozen selection rule's resource-cost score, not currency. These paired calibration observations are not a population safety guarantee.

All checkpoint hashes are bound to the [complete audit](calibration-closure-audit-001.json); model costs reconcile with the [final analysis](calibration-closure-analysis-001.md). [The JSON explanation](rejection-explanation-001.json) retains the full validation feedback, stage decisions and calibration records.

Failed and invalid requests remain charged. This explanation adds no simulator or model executions.
