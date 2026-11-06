# Astra SurRoL: Final audited report

Audit state: **final**. Terminal attempts 100/100; valid outcomes 100/100; infrastructure errors 0; provider-error cells 0; pending 0.

Frozen manifest: `bc8c24acdc3c49559450313454bf057abd2c70ef95a0a4220adeffcde2d6f6f5`.

| Task | Outcome | Success / planned | Rate | Policy failures | Infra | Pending |
|---|---|---:|---:|---:|---:|---:|
| NeedleReach | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| NeedlePick | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| GauzeRetrieve | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| PegTransfer | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| NeedleRegrasp | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| BiPegTransfer | goal_success | 9/10 | 90.0% | 1 | 0 | 0 |
| ECMReach | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| MisOrient | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| StaticTrack | goal_success | 10/10 | 100.0% | 0 | 0 | 0 |
| ActiveTrack | survival_500_steps | 10/10 | 100.0% | 0 | 0 | 0 |

Goal tasks: 89/90. ActiveTrack survival: 10/10. Mixed outcome total: 99/100.

| Usage / time | Observed sum | Observed cells / 100 | Mean observed |
|---|---:|---:|---:|
| input_tokens | 3954539 | 100/100 | 39545.39 |
| cached_input_tokens | 2520448 | 100/100 | 25204.48 |
| output_tokens | 33817 | 100/100 | 338.17 |
| reasoning_output_tokens | 2761 | 100/100 | 27.61 |
| total_tokens | 3988356 | 100/100 | 39883.56 |
| wall_s | 2613.0000000000005 | 100/100 | 26.13 |
| policy_wall_s | 2222.018819948001 | 100/100 | 22.22 |
| total_wall_s | 2472.9171662629956 | 100/100 | 24.73 |
| generation_elapsed_s | 2221.3940000000007 | 100/100 | 22.21 |

| Task | Astra / 10 | Oracle reference / 10 | Handwritten expert / 10 |
|---|---:|---:|---:|
| NeedleReach | 10 | 10 | 10 |
| NeedlePick | 10 | 10 | 10 |
| GauzeRetrieve | 10 | 10 | 10 |
| PegTransfer | 10 | 10 | 10 |
| NeedleRegrasp | 10 | 9 | 10 |
| BiPegTransfer | 9 | 8 | 9 |
| ECMReach | 10 | 10 | 10 |
| MisOrient | 10 | 9 | 10 |
| StaticTrack | 10 | 10 | 10 |
| ActiveTrack | 10 | 10 | 10 |

ActiveTrack tracking quality (separate from survival):

Full-horizon center-error metrics available for 10/10 planned episodes. Mean of those episode means: 2.4886 px; worst recorded error among them: 102.626 px.

| Seed | Track coverage / episode steps | Actual sample count | Whole-episode mean px | Whole-episode worst px | Quality status |
|---|---:|---:|---:|---:|---|
| 0 | 500/500 | not recorded | 4.629 | 95.085 | whole_horizon_single_track_call |
| 1 | 500/500 | not recorded | 1.611 | 49.61 | whole_horizon_single_track_call |
| 2 | 500/500 | not recorded | 0.791 | 56.525 | whole_horizon_single_track_call |
| 3 | 500/500 | not recorded | 2.038 | 94.913 | whole_horizon_single_track_call |
| 4 | 500/500 | not recorded | 1.275 | 70.243 | whole_horizon_single_track_call |
| 5 | 500/500 | not recorded | 3.376 | 67.198 | whole_horizon_single_track_call |
| 6 | 500/500 | not recorded | 2.208 | 102.626 | whole_horizon_single_track_call |
| 7 | 500/500 | not recorded | 4.806 | 81.104 | whole_horizon_single_track_call |
| 8 | 500/500 | not recorded | 1.402 | 90.271 | whole_horizon_single_track_call |
| 9 | 500/500 | not recorded | 2.75 | 101.665 | whole_horizon_single_track_call |

Each track call's rounded mean/worst, requested target, and step coverage are retained in JSON. Only a single call covering the whole 500-step horizon can supply whole-call quality without an explicit sample count; multiple calls require recorded sample_count for weighting. Zero-step fallback means are excluded.

The native openai runtime records requested model/options but does not retain each provider response model field. A separate local gateway probe returned gpt-6-astra. This report covers the current SurRoL state-observation extension, including disclosed expert/private hints; it does not cover the original paper's other simulators. RGB-only is a RoboDojo-specific protocol, not a requirement for all PyRUA mechanism reproductions.

- Rates use frozen planned denominators, including infrastructure failures and pending cells.
- Partial snapshots are not final benchmark results.
- The 100-cell aggregate mixes 90 goal-success outcomes with 10 ActiveTrack survival outcomes.
- Token/time means use the explicitly reported observation count; missing usage is never zero-filled.
- Wall-time sums are per-attempt compute duration, not elapsed makespan when jobs run concurrently.
- Official oracle is a reference policy, not a mathematical performance upper bound.
- Historical DeepSeek comparisons are confounded by runtime, request protocol, budgets/feedback, and environment differences; no isolated model effect is established.
- ActiveTrack seeds do not identify paired trajectories across independent processes.

JSON retains the frozen configuration, per-cell categories, usage coverage, and raw-artifact SHA-256 provenance.
