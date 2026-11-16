# Native online PyRUA: sealed-trajectory profile

Read-only analysis of 100 normal and 36 stress episodes. No new model calls or simulator rollouts.
All result receipts match the prior final audit; every recorded evidence seal and request/response hash was checked.
This verifies trace identity and accounting, not the correctness of a new method or arbitrary Python transformations.

## Cohorts

| Group | Episodes | Observed success | Provider faults | Calls | Calls/episode | Known tokens | Unknown usage calls | Cached/input |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| native_normal | 100 | 99 | 1 | 386 | 3.86 | 4,608,119 | 1 | 66.6% |
| native_stress | 36 | 32 | 1 | 223 | 6.19 | 2,793,498 | 1 | 85.0% |

One stress provider fault has an unknown completed-policy endpoint; its observed backend failure is not an established algorithm failure. The normal provider fault occurred after environment success.
Unknown usage is not zero. Token totals include repeated cached inputs; no dollar cost is inferred.

## Calls by observed response type

These labels describe responses, not why a model decision was necessary. Finish is part of the native protocol and is not freely removable.

| Group | Response phase | Calls | Model wait total (s) | Known tokens |
|---|---|---:|---:|---:|
| native_normal | continuation | 186 | 985.92 | 2,315,899 |
| native_normal | finish_only | 99 | 386.89 | 1,218,242 |
| native_normal | initial_generation | 100 | 458.56 | 1,073,978 |
| native_normal | provider_error | 1 | 0.25 | 0 |
| native_stress | continuation | 152 | 858.91 | 1,929,206 |
| native_stress | finish_only | 35 | 151.00 | 481,876 |
| native_stress | initial_generation | 35 | 186.71 | 382,416 |
| native_stress | provider_error | 1 | 5.58 | 0 |

## Request byte composition

Serialized UTF-8 bytes are not tokens or billed cost. Components omit JSON envelope/separator bytes.

| Group | Initial messages | Tool schemas | Assistant history | Tool-result history | Other/envelope |
|---|---:|---:|---:|---:|---:|
| native_normal | 91.0% | 1.9% | 1.5% | 5.3% | 0.2% |
| native_stress | 87.1% | 2.1% | 2.5% | 8.1% | 0.3% |

## Historical timing (not controlled speed comparisons)

Model wait is provider roundtrip wall time, not isolated inference time. Process time includes startup and wrapper work. Tool time is the observed cell duration, not real robot duration.

| Group | Median process (s) | Median execution (s) | Median model wait (s) | Median tool time (s) | Median per-episode wait/execution |
|---|---:|---:|---:|---:|---:|
| native_normal | 28.01 | 17.21 | 15.00 | 0.37 | 97.2% |
| native_stress | 42.48 | 30.76 | 29.60 | 1.31 | 95.3% |

## By task

| Group/task | N | Observed success | Calls/episode | Known tokens/episode | State queries |
|---|---:|---:|---:|---:|---:|
| native_normal/ActiveTrack | 10 | 10 | 2.00 | 20543 | 27 |
| native_normal/BiPegTransfer | 10 | 9 | 8.30 | 110040 | 126 |
| native_normal/ECMReach | 10 | 10 | 2.00 | 21163 | 10 |
| native_normal/GauzeRetrieve | 10 | 10 | 4.00 | 47179 | 30 |
| native_normal/MisOrient | 10 | 10 | 2.80 | 30042 | 19 |
| native_normal/NeedlePick | 10 | 10 | 4.00 | 47072 | 30 |
| native_normal/NeedleReach | 10 | 10 | 2.70 | 30190 | 19 |
| native_normal/NeedleRegrasp | 10 | 10 | 6.00 | 75892 | 111 |
| native_normal/PegTransfer | 10 | 10 | 4.80 | 57248 | 46 |
| native_normal/StaticTrack | 10 | 10 | 2.00 | 21443 | 10 |
| native_stress/BiPegTransfer | 12 | 9 | 8.58 | 113825 | 152 |
| native_stress/NeedlePick | 12 | 11 | 4.50 | 52869 | 44 |
| native_stress/PegTransfer | 12 | 12 | 5.50 | 66098 | 62 |

ActiveTrack measures fixed-horizon survival and is separate from the nine goal-completion tasks.
The machine-readable profile also separates those panels, records each call's syntax and terminal-state context, and preserves hashes without copying raw prompts or responses.
No semantic call-elimination claim, counterfactual success estimate, causal timing gain, or new performance result follows from this profile.
