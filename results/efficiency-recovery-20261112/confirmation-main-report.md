# Independent confirmation: complete paired results

All 1,584 declared episodes are included. Source cohorts remain separate; the 136 native online episodes are counted once.

Machine-readable comparison: [confirmation-main-paired-final.json](confirmation-main-paired-final.json).

Complete clean matrix: False. Classified provider faults: 2. Artifact completeness does not imply uninterrupted service.

## Completion and all-attempt resources

Physical steps include failures in this table and are not a speed ranking. Concurrent elapsed/process times are resource measurements, not controlled latency gains.

| Source / setting | Policy | Success | Steps | State queries | Local retries | Calls | Tokens | Model wait (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| source0/normal | Original | 97/100 | 7,123 | 410 | 0 | 0 | 0 | 0.00 |
| source0/normal | Speed | 98/100 | 6,870 | 410 | 0 | 0 | 0 | 0.00 |
| source0/normal | Recovery | 100/100 | 7,131 | 1,243 | 13 | 0 | 0 | 0.00 |
| source0/normal | Speed + recovery | 98/100 | 6,883 | 1,247 | 13 | 0 | 0 | 0.00 |
| source0/normal | Speed + flags | 98/100 | 6,883 | 1,247 | 13 | 0 | 0 | 0.00 |
| source0/stress | Original | 24/36 | 1,472 | 228 | 0 | 0 | 0 | 0.00 |
| source0/stress | Speed | 29/36 | 1,291 | 228 | 0 | 0 | 0 | 0.00 |
| source0/stress | Recovery | 34/36 | 1,454 | 862 | 26 | 0 | 0 | 0.00 |
| source0/stress | Speed + recovery | 36/36 | 1,272 | 859 | 25 | 0 | 0 | 0.00 |
| source0/stress | Speed + flags | 36/36 | 1,275 | 864 | 30 | 0 | 0 | 0.00 |
| source1/normal | Original | 28/30 | 2,120 | 135 | 0 | 0 | 0 | 0.00 |
| source1/normal | Speed | 27/30 | 2,054 | 135 | 0 | 0 | 0 | 0.00 |
| source1/normal | Recovery | 29/30 | 2,127 | 401 | 6 | 0 | 0 | 0.00 |
| source1/normal | Speed + recovery | 28/30 | 2,059 | 404 | 5 | 0 | 0 | 0.00 |
| source1/normal | Speed + flags | 28/30 | 2,059 | 404 | 5 | 0 | 0 | 0.00 |
| source1/stress | Original | 18/36 | 1,513 | 263 | 0 | 0 | 0 | 0.00 |
| source1/stress | Speed | 23/36 | 1,361 | 264 | 0 | 0 | 0 | 0.00 |
| source1/stress | Recovery | 29/36 | 1,516 | 948 | 29 | 0 | 0 | 0.00 |
| source1/stress | Speed + recovery | 29/36 | 1,350 | 949 | 23 | 0 | 0 | 0.00 |
| source1/stress | Speed + flags | 31/36 | 1,348 | 951 | 29 | 0 | 0 | 0.00 |
| source2/normal | Original | 28/30 | 2,121 | 126 | 0 | 0 | 0 | 0.00 |
| source2/normal | Speed | 29/30 | 2,047 | 126 | 0 | 0 | 0 | 0.00 |
| source2/normal | Recovery | 30/30 | 2,119 | 389 | 6 | 0 | 0 | 0.00 |
| source2/normal | Speed + recovery | 29/30 | 2,050 | 388 | 4 | 0 | 0 | 0.00 |
| source2/normal | Speed + flags | 29/30 | 2,050 | 388 | 4 | 0 | 0 | 0.00 |
| source2/stress | Original | 19/36 | 1,478 | 228 | 0 | 0 | 0 | 0.00 |
| source2/stress | Speed | 32/36 | 1,283 | 228 | 0 | 0 | 0 | 0.00 |
| source2/stress | Recovery | 27/36 | 1,469 | 900 | 25 | 0 | 0 | 0.00 |
| source2/stress | Speed + recovery | 35/36 | 1,289 | 879 | 19 | 0 | 0 | 0.00 |
| source2/stress | Speed + flags | 36/36 | 1,290 | 883 | 25 | 0 | 0 | 0.00 |

## Predeclared paired success contrasts

Candidate is speed + recovery. Differences and confidence intervals use equal task weights and paired scene bootstrap; gains/losses use all paired scenes. The four tests in each source/setting family use Holm adjustment. No equivalence claim follows from a nonsignificant difference.

| Source / setting | Reference | N | Gains | Losses | Macro difference, pp [95% CI] | Exact p | Holm p |
|---|---|---:|---:|---:|---|---:|---:|
| source0/normal | Original | 100 | 3 | 2 | +1.00 [-3.00, +5.00] | 1 | 1 |
| source0/normal | Speed | 100 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source0/normal | Recovery | 100 | 0 | 2 | -2.00 [-5.00, +0.00] | 0.5 | 1 |
| source0/normal | Speed + flags | 100 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source0/stress | Original | 36 | 12 | 0 | +33.33 [+19.44, +50.00] | 0.0004883 | 0.001953 |
| source0/stress | Speed | 36 | 7 | 0 | +19.44 [+8.33, +33.33] | 0.01562 | 0.04688 |
| source0/stress | Recovery | 36 | 2 | 0 | +5.56 [+0.00, +13.89] | 0.5 | 1 |
| source0/stress | Speed + flags | 36 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source1/normal | Original | 30 | 1 | 1 | +0.00 [-6.67, +6.67] | 1 | 1 |
| source1/normal | Speed | 30 | 1 | 0 | +3.33 [+0.00, +10.00] | 1 | 1 |
| source1/normal | Recovery | 30 | 0 | 1 | -3.33 [-10.00, +0.00] | 1 | 1 |
| source1/normal | Speed + flags | 30 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source1/stress | Original | 36 | 12 | 1 | +30.56 [+16.67, +44.44] | 0.003418 | 0.01367 |
| source1/stress | Speed | 36 | 6 | 0 | +16.67 [+5.56, +27.78] | 0.03125 | 0.09375 |
| source1/stress | Recovery | 36 | 1 | 1 | +0.00 [-8.33, +8.33] | 1 | 1 |
| source1/stress | Speed + flags | 36 | 0 | 2 | -5.56 [-13.89, +0.00] | 0.5 | 1 |
| source2/normal | Original | 30 | 2 | 1 | +3.33 [-6.67, +13.33] | 1 | 1 |
| source2/normal | Speed | 30 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source2/normal | Recovery | 30 | 0 | 1 | -3.33 [-10.00, +0.00] | 1 | 1 |
| source2/normal | Speed + flags | 30 | 0 | 0 | +0.00 [+0.00, +0.00] | 1 | 1 |
| source2/stress | Original | 36 | 16 | 0 | +44.44 [+30.56, +58.33] | 3.052e-05 | 0.0001221 |
| source2/stress | Speed | 36 | 3 | 0 | +8.33 [+0.00, +16.67] | 0.25 | 0.5 |
| source2/stress | Recovery | 36 | 8 | 0 | +22.22 [+11.11, +36.11] | 0.007812 | 0.02344 |
| source2/stress | Speed + flags | 36 | 0 | 1 | -2.78 [-8.33, +0.00] | 1 | 1 |

## Paired motion efficiency on common successes

Each row uses only scenes where both named policies succeed; the complete success denominator is reported above. PSM normal subsets exclude unchanged camera tasks. Positive relative reduction means fewer steps; candidate-minus-reference step differences are negative for fewer steps. Confidence intervals are conditional on the shared-success subset.

| Source / setting | Reference | Shared successes | Reference / candidate steps | Macro step reduction | Macro step difference [95% CI] |
|---|---|---:|---:|---:|---|
| source0/normal/psm | Original | 55 | 1,594 / 1,393 | 11.13% | -3.84 [-4.08, -3.60] |
| source0/normal/psm | Speed | 58 | 1,497 / 1,510 | -0.81% | +0.22 [+0.08, +0.38] |
| source0/normal/psm | Recovery | 58 | 1,749 / 1,510 | 11.88% | -4.17 [-4.37, -3.97] |
| source0/normal/psm | Speed + flags | 58 | 1,510 / 1,510 | 0.00% | +0.00 [+0.00, +0.00] |
| source0/stress/psm | Original | 24 | 935 / 823 | 11.70% | -4.55 [-5.14, -3.96] |
| source0/stress/psm | Speed | 29 | 1,011 / 1,019 | -0.84% | +0.31 [+0.13, +0.50] |
| source0/stress/psm | Recovery | 34 | 1,369 / 1,195 | 12.86% | -5.15 [-5.57, -4.71] |
| source0/stress/psm | Speed + flags | 36 | 1,275 / 1,272 | 0.22% | -0.08 [-0.17, +0.00] |
| source1/normal/psm | Original | 15 | 425 / 372 | 10.69% | -3.72 [-4.08, -3.36] |
| source1/normal/psm | Speed | 15 | 370 / 372 | -0.50% | +0.11 [+0.00, +0.33] |
| source1/normal/psm | Recovery | 16 | 464 / 403 | 11.25% | -3.92 [-4.25, -3.58] |
| source1/normal/psm | Speed + flags | 16 | 403 / 403 | 0.00% | +0.00 [+0.00, +0.00] |
| source1/stress/psm | Original | 17 | 686 / 605 | 11.14% | -4.34 [-5.10, -3.69] |
| source1/stress/psm | Speed | 23 | 818 / 820 | -0.49% | +0.17 [+0.00, +0.33] |
| source1/stress/psm | Recovery | 28 | 1,134 / 985 | 12.79% | -5.20 [-5.69, -4.67] |
| source1/stress/psm | Speed + flags | 29 | 1,032 / 1,031 | 0.08% | -0.03 [-0.08, +0.00] |
| source2/normal/psm | Original | 15 | 417 / 368 | 11.87% | -3.42 [-3.69, -3.14] |
| source2/normal/psm | Speed | 17 | 439 / 442 | -0.65% | +0.17 [+0.00, +0.39] |
| source2/normal/psm | Recovery | 17 | 506 / 442 | 12.94% | -3.86 [-4.11, -3.61] |
| source2/normal/psm | Speed + flags | 17 | 442 / 442 | 0.00% | +0.00 [+0.00, +0.00] |
| source2/stress/psm | Original | 19 | 726 / 646 | 8.57% | -3.31 [-4.29, -2.03] |
| source2/stress/psm | Speed | 32 | 1,124 / 1,141 | -1.58% | +0.57 [+0.30, +0.83] |
| source2/stress/psm | Recovery | 27 | 1,064 / 938 | 11.45% | -4.51 [-5.05, -3.93] |
| source2/stress/psm | Speed + flags | 35 | 1,254 / 1,251 | 0.24% | -0.09 [-0.18, +0.00] |

The full JSON also retains all five-arm common-success subsets, path lengths, per-task reductions and excluded tasks. PSM subset contrasts are descriptive; the predeclared success-test families are reported above.

## Native online reference and scheduling

Native comparisons and schedule comparisons are exploratory and service-inclusive. Physical completion achieved before a provider fault is retained; an interrupted attempt without completion has an unknown policy endpoint. Its completion sensitivity bounds are not confidence intervals. The online reference uses native prompts/tools without cached-program observations. Its repeated appearance below does not represent repeated executions.

| Source / setting | Native observed completion | Combined success | Native faults / unknown endpoints | Native completion count bounds | Native / combined calls | Native / combined tokens |
|---|---:|---:|---:|---:|---:|---:|
| source0/normal | 99/100 | 98/100 | 1 / 0 | [99, 99] / 100 | 386 / 0 | 4,608,119 + unknown in 1 episodes / 0 |
| source0/stress | 32/36 | 36/36 | 1 / 1 | [32, 33] / 36 | 223 / 0 | 2,793,498 + unknown in 1 episodes / 0 |
| source1/normal | 30/30 | 28/30 | 0 / 0 | [30, 30] / 30 | 111 / 0 | 1,321,583 / 0 |
| source1/stress | 32/36 | 29/36 | 1 / 1 | [32, 33] / 36 | 223 / 0 | 2,793,498 + unknown in 1 episodes / 0 |
| source2/normal | 30/30 | 29/30 | 0 / 0 | [30, 30] / 30 | 111 / 0 | 1,321,583 / 0 |
| source2/stress | 32/36 | 35/36 | 1 / 1 | [32, 33] / 36 | 223 / 0 | 2,793,498 + unknown in 1 episodes / 0 |

| Schedule, source 0 stress | Observed completion | Calls | Replacements | Tokens | Invalid proposals | Provider faults / unknown endpoints |
|---|---:|---:|---:|---:|---:|---:|
| Speed + recovery | 36/36 | 0 | 0 | 0 | 0 | 0 / 0 |
| Local-first | 36/36 | 6 | 6 | 107,860 | 0 | 0 / 0 |
| Periodic | 36/36 | 69 | 55 | 1,124,647 | 0 | 0 / 0 |
| Flag-triggered | 32/36 | 22 | 21 | 398,538 | 0 | 0 / 0 |
| Native online | 32/36 | 223 | 0 | 2,793,498 + unknown in 1 episodes | 0 | 1 / 1 |

### Retained infrastructure outcomes

- `ActiveTrack_r0_s1007_clean_online`: HTTP 503; observed backend success True; unknown policy endpoint False.
- `NeedlePick_r0_s1000_position6_online`: HTTP 502; observed backend success False; unknown policy endpoint True.

## Observed per-episode time distributions

Supplemental descriptive summaries include every attempt, including early failures and provider interruptions. Process wall time includes simulator startup and teardown; model wait is part of execution time. Concurrent scheduling and availability confound method comparisons, so these values are not controlled speedup estimates. The JSON retains startup/execution distributions and unknown-duration counts as well.

| Setting | Policy | N | Process wall median / p90 (s) | Model wait median / p90 (s) |
|---|---|---:|---:|---:|
| source0/normal | Original | 100 | 12.50 / 16.83 | 0.00 / 0.00 |
| source0/normal | Speed | 100 | 12.52 / 16.14 | 0.00 / 0.00 |
| source0/normal | Recovery | 100 | 12.68 / 15.70 | 0.00 / 0.00 |
| source0/normal | Speed + recovery | 100 | 12.80 / 16.56 | 0.00 / 0.00 |
| source0/normal | Speed + flags | 100 | 12.47 / 16.00 | 0.00 / 0.00 |
| source0/normal | Native online | 100 | 28.01 / 49.48 | 15.00 / 36.21 |
| source0/stress schedules | Speed + recovery | 36 | 13.55 / 15.36 | 0.00 / 0.00 |
| source0/stress schedules | Local-first | 36 | 13.58 / 49.08 | 0.00 / 33.30 |
| source0/stress schedules | Periodic | 36 | 44.91 / 77.04 | 32.07 / 61.81 |
| source0/stress schedules | Flag-triggered | 36 | 15.09 / 70.90 | 0.00 / 56.15 |
| source0/stress schedules | Native online | 36 | 42.48 / 72.37 | 29.60 / 57.11 |

## Unique confirmation cost and research amortization

| Resource | All 1,584 attempts |
|---|---:|
| env_steps | 88,874 |
| path_m_total | 257.529 |
| public_state_queries | 20,929 |
| local_retries | 325 |
| model_calls | 706 |
| model_wait_s | 5,331.895 |
| process_wall_s | 26,605.913 |
| startup_s | 2,878.333 |
| execution_s | 7,661.026 |
| input_tokens | 8,891,676 + unknown in 2 episodes |
| output_tokens | 140,986 + unknown in 2 episodes |
| total_tokens | 9,032,662 + unknown in 2 episodes |
| cached_input_tokens | 5,401,728 + unknown in 2 episodes |
| reasoning_output_tokens | 26,378 + unknown in 2 episodes |

Preconfirmation research consumed 4,077,802 known tokens, with 1 request(s) of unknown usage. The known-usage primary-normal online-minus-combined difference is 46,081.19 tokens per attempted episode, with 1 deployment episode(s) of incomplete usage. The known-usage ratio corresponds to 88.49 such deployments when savings are positive. Break-even identified from complete usage: False. With unknown usage in numerator or denominator, this ratio is neither a proven lower nor upper bound; it includes discarded research and is not a dollar calculation.

Cached input and reasoning output are subsets of input/output tokens and must not be added again. See the final campaign ledger for all screening, confirmation, source construction and failed attempts.

## Complete task and condition breakdown

| Source / setting / subgroup | Original | Speed | Recovery | Combined | Simple flags |
|---|---:|---:|---:|---:|---:|
| source0/normal/task/ActiveTrack | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/BiPegTransfer | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/ECMReach | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/GauzeRetrieve | 10/10 | 8/10 | 10/10 | 8/10 | 8/10 |
| source0/normal/task/MisOrient | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/NeedlePick | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/NeedleReach | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/NeedleRegrasp | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/PegTransfer | 7/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/task/StaticTrack | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| source0/normal/condition/clean | 97/100 | 98/100 | 100/100 | 98/100 | 98/100 |
| source0/stress/task/BiPegTransfer | 7/12 | 8/12 | 12/12 | 12/12 | 12/12 |
| source0/stress/task/NeedlePick | 9/12 | 11/12 | 11/12 | 12/12 | 12/12 |
| source0/stress/task/PegTransfer | 8/12 | 10/12 | 11/12 | 12/12 | 12/12 |
| source0/stress/condition/attenuation_long | 6/12 | 10/12 | 10/12 | 12/12 | 12/12 |
| source0/stress/condition/attenuation_strong | 7/12 | 7/12 | 12/12 | 12/12 | 12/12 |
| source0/stress/condition/position6 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| source1/normal/task/ActiveTrack | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/BiPegTransfer | 2/3 | 2/3 | 2/3 | 2/3 | 2/3 |
| source1/normal/task/ECMReach | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/GauzeRetrieve | 3/3 | 2/3 | 3/3 | 2/3 | 2/3 |
| source1/normal/task/MisOrient | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/NeedlePick | 2/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/NeedleReach | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/NeedleRegrasp | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/PegTransfer | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/task/StaticTrack | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source1/normal/condition/clean | 28/30 | 27/30 | 29/30 | 28/30 | 28/30 |
| source1/stress/task/BiPegTransfer | 4/12 | 4/12 | 7/12 | 7/12 | 7/12 |
| source1/stress/task/NeedlePick | 4/12 | 9/12 | 12/12 | 12/12 | 12/12 |
| source1/stress/task/PegTransfer | 10/12 | 10/12 | 10/12 | 10/12 | 12/12 |
| source1/stress/condition/attenuation_long | 4/12 | 8/12 | 8/12 | 9/12 | 10/12 |
| source1/stress/condition/attenuation_strong | 6/12 | 6/12 | 10/12 | 9/12 | 10/12 |
| source1/stress/condition/position6 | 8/12 | 9/12 | 11/12 | 11/12 | 11/12 |
| source2/normal/task/ActiveTrack | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/BiPegTransfer | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/ECMReach | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/GauzeRetrieve | 3/3 | 2/3 | 3/3 | 2/3 | 2/3 |
| source2/normal/task/MisOrient | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/NeedlePick | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/NeedleReach | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/NeedleRegrasp | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/PegTransfer | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/task/StaticTrack | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| source2/normal/condition/clean | 28/30 | 29/30 | 30/30 | 29/30 | 29/30 |
| source2/stress/task/BiPegTransfer | 3/12 | 10/12 | 7/12 | 12/12 | 12/12 |
| source2/stress/task/NeedlePick | 9/12 | 11/12 | 11/12 | 12/12 | 12/12 |
| source2/stress/task/PegTransfer | 7/12 | 11/12 | 9/12 | 11/12 | 12/12 |
| source2/stress/condition/attenuation_long | 5/12 | 10/12 | 7/12 | 11/12 | 12/12 |
| source2/stress/condition/attenuation_strong | 6/12 | 10/12 | 9/12 | 12/12 | 12/12 |
| source2/stress/condition/position6 | 8/12 | 12/12 | 11/12 | 12/12 | 12/12 |

## Provenance

Comparison SHA-256: `f61d9d6be0291f013924a6bf9bc9617ec149f500ba865e76db481ed7b0765a4a`.

The comparison binds the frozen manifest, complete audit, construction ledger and analysis source. Raw result hashes and initial-condition fingerprints are checked before final analysis. All scenes used during development remain outside the independent matrix.
