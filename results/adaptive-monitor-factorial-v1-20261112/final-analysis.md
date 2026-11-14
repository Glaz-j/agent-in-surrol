# Adaptive program/monitor learning and whole-program controls

| Arm | Clean | Strong | Novel | Total | Steps | Queries | Runtime tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| original | 94/100 | 41/60 | 25/60 | 160/220 | 11226 | 1080 | 0 |
| seed_fixed | 98/100 | 49/60 | 33/60 | 180/220 | 11068 | 1475 | 0 |
| A | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1508 | 0 |
| random_search | 98/100 | 59/60 | 53/60 | 210/220 | 11073 | 1778 | 0 |
| B | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1127 | 0 |
| stack | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1508 | 0 |
| joint | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1662 | 0 |
| threshold | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1166 | 0 |
| periodic | 98/100 | 49/60 | 33/60 | 180/220 | 11067 | 1394 | 0 |
| direct_replan | 96/100 | 56/60 | 41/60 | 193/220 | 11672 | 1402 | 538816 |
| whole_program/direct | 94/100 | 41/60 | 23/60 | 158/220 | 11218 | 470 | 0 |
| whole_program/text_guidance | 98/100 | 41/60 | 23/60 | 162/220 | 11230 | 460 | 0 |
| whole_program/code_retrieval | 98/100 | 41/60 | 23/60 | 162/220 | 11249 | 560 | 0 |

Costs above cover evaluation only; disjoint development, calibration and historical costs are in the accompanying JSON.

| Reference | Candidate | Repairs | Regressions | Identical physical trajectories |
|---|---|---:|---:|---:|
| original | seed_fixed | 20 | 0 | 125 |
| original | A | 20 | 0 | 126 |
| original | random_search | 50 | 0 | 116 |
| original | B | 20 | 0 | 126 |
| original | stack | 20 | 0 | 126 |
| original | joint | 20 | 0 | 126 |
| original | threshold | 20 | 0 | 126 |
| original | periodic | 20 | 0 | 126 |
| original | direct_replan | 38 | 5 | 72 |
| original | whole_program/direct | 0 | 2 | 183 |
| original | whole_program/text_guidance | 4 | 2 | 165 |
| original | whole_program/code_retrieval | 4 | 2 | 146 |
| A | joint | 0 | 0 | 220 |
| B | joint | 0 | 0 | 220 |
| stack | joint | 0 | 0 | 220 |
| random_search | joint | 0 | 30 | 181 |
| threshold | joint | 0 | 0 | 220 |
| periodic | joint | 0 | 0 | 220 |
| direct_replan | joint | 5 | 18 | 104 |
| whole_program/direct | joint | 22 | 0 | 93 |
| whole_program/text_guidance | joint | 18 | 0 | 95 |
| whole_program/code_retrieval | joint | 18 | 0 | 97 |

- Every arm has 220 attempts: 100 clean, 60 strong, 60 novel attenuation. The latter two are six manipulation tasks, not all ten tasks.
- Scene seeds are paired across arms; perturbation variants and methods sharing a scene are not independent statistical samples. Results are descriptive, without a significance claim.
- All failures and invalid runs remain in episode denominators and costs. Missing cost fields and unknown provider usage are explicitly retained.
- Success and exact physical trajectory changes are reported separately; an altered trajectory alone does not establish useful transfer.
- Three learner-new PSM tasks are separate from the four ECM tasks. Monitor arms use original-code ECM fallback; whole-program controls may change ECM code.
- Monitor silent failure is an episode-level observation metric. No comparable monitor-risk estimate is assigned to whole-program controls.
- Resource groups are disjoint spending records, not equalized per-arm training costs. Shared seed, A-to-stack reuse, prior memory and historical source generation remain disclosed.
- The new control extension has zero new model calls, but its historical program generation was paid and is reported separately.
- Historical monitor candidate cost is outside the new ledger. Equal runtime budgets do not establish equal end-to-end learning cost.
- Concurrent-run wall-clock durations include contention; action, query and token measurements are the primary cost comparisons.
- This analysis does not establish portability beyond SurRoL or completion of the separate continual-skill study.
