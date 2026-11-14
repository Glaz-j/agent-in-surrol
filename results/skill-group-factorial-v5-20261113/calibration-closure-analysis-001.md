# Native skill structure and conditional version factorial

| Arm | Clean | Strong | Novel | Total | Evaluation episodes with skill-body execution | Queries |
|---|---:|---:|---:|---:|---:|---:|
| original | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |
| seed_fixed | 99/100 | 43/60 | 23/60 | 165/220 | 150 | 2160 |
| A | 99/100 | 43/60 | 23/60 | 165/220 | 150 | 2100 |
| B | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |
| stack | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |
| joint | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |
| atomic | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |
| fixed | 97/100 | 43/60 | 23/60 | 163/220 | 0 | 1080 |

| Reference → joint | Repairs | Regressions | Identical trajectories |
|---|---:|---:|---:|
| original → joint | 0 | 0 | 220/220 |
| A → joint | 0 | 2 | 216/220 |
| B → joint | 0 | 0 | 220/220 |
| stack → joint | 0 | 0 | 220/220 |
| atomic → joint | 0 | 0 | 220/220 |
| fixed → joint | 0 | 0 | 220/220 |

- Each arm evaluates 100 clean, 60 strong and 60 novel-disturbance scenes. Training families use new source programs; learner-new manipulation families are separated from camera fallback.
- A optimizes structure and bodies with a fixed version; B learns routing for the shared seed; stack fits routing after A selection; joint uses routing evidence during search. Atomic and fixed boundaries receive their own searches.
- V5 uses the audited reachability compiler, consistent fixed-structure request contracts and up to two guard-feasible probes per scene/version. All eight arms receive this acquisition rule where needed. The initialization and method-development diagnostic are historical exposed-development evidence; no old learned model or held-out outcome trains these branches.
- Report actual body execution separately from completion. Unused or unmatched versions and original fallbacks cannot establish successful skill transfer.
- Failures and rejected calls retain all recorded costs. Shared seed/atomic data, calibration and evaluation are included once in campaign totals; no invented equal per-arm allocation of shared history.
- Durations are summed resource time, not elapsed campaign duration. Repeated paired scenes across arms are correlated. Sequential task orders and negative transfer require the separate continual study.
