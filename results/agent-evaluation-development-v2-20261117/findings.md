# Development coverage

These are implementation and resource checks on an already-exposed development scene per task, all at high reasoning effort. They are not held-out rankings or paper headline results.

Audited episodes: **50**. Native task successes: **48/50**. Client requests: **234**. Reported total tokens: **2,823,557**.

| Method | Successes | Requests | Input | Cached input | Output | Reported reasoning* | Protocol seconds, all attempts |
|---|---:|---:|---:|---:|---:|---:|---:|
| direct | 10/10 | 70 | 839,788 | 666,368 | 2,938 | 299 | 369.79 |
| react | 10/10 | 82 | 990,892 | 788,480 | 3,860 | 437 | 442.66 |
| cap | 9/10 | 10 | 104,153 | 10,368 | 7,861 | 1,829 | 233.16 |
| codeact | 9/10 | 33 | 401,769 | 277,888 | 5,909 | 1,358 | 400.72 |
| pyrua | 10/10 | 39 | 462,860 | 334,720 | 3,527 | 451 | 234.41 |

*Reported reasoning is a subset of output usage, not an additional token charge. Cached input is a subset of input. No tariff or dollar-cost estimate is asserted.

## Mechanism coverage

- NeedleReach / react: explicit thought actions 1; request roles {"online": 4}.
- NeedleReach / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- NeedlePick / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- NeedlePick / react: explicit thought actions 1; request roles {"online": 9}.
- GauzeRetrieve / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- GauzeRetrieve / react: explicit thought actions 1; request roles {"online": 10}.
- PegTransfer / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- PegTransfer / react: explicit thought actions 1; request roles {"online": 10}.
- NeedleRegrasp / react: explicit thought actions 2; request roles {"online": 13}.
- NeedleRegrasp / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- BiPegTransfer / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- BiPegTransfer / react: explicit thought actions 1; request roles {"online": 19}.
- ECMReach / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- ECMReach / react: explicit thought actions 1; request roles {"online": 4}.
- MisOrient / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- MisOrient / react: explicit thought actions 1; request roles {"online": 5}.
- StaticTrack / cap: explicit thought actions None; request roles {"policy_generation": 1}.
- StaticTrack / react: explicit thought actions 1; request roles {"online": 4}.
- ActiveTrack / react: explicit thought actions 1; request roles {"online": 4}.
- ActiveTrack / cap: explicit thought actions None; request roles {"policy_generation": 1}.

## Unsuccessful tasks

- NeedleRegrasp / cap: runtime status `completed`, 11 environment steps, 1 requests. Inspect its raw trace before assigning a cause.
- BiPegTransfer / codeact: runtime status `completed`, 50 environment steps, 6 requests. Inspect its raw trace before assigning a cause.

## Resource planning

At this slice's mean reported total usage, 2,700 episodes would use approximately **152,472,078 tokens**. This is a planning extrapolation, not a bound: it uses high-effort, clean, known-seed episodes; new scenes, lower efforts and robustness conditions can change usage. Cache-adjusted cost and service latency cannot be inferred from total tokens alone.

All attempts, helper calls, raw provider receipts, initial-state fingerprints, actual actions and native verdicts are retained. The independent auditor recomputed usage and checked within-scene information, runtime and initial-state parity. Ordinary policy failures were not replaced.
