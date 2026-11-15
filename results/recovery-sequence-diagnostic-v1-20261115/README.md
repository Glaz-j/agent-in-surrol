# Sequential recovery: two simple interventions are jointly necessary in one development case

All 16 native attempts passed the complete audit, with exact physical and
source-state prefixes checked before each paired intervention. The diagnostic
uses two previously exposed NeedlePick development scenes, not held-out tests.
All eight arms use the same fresh checks, original source continuation, 50-step
horizon and maximum two recovery invocations.

| Early recovery at point 1 | Late recovery at point 3 | Success / 2 | Physical steps | State queries |
|---|---|---:|---:|---:|
| None | None | 1 | 80 | 13 |
| Simple | None | 1 | 82 | 15 |
| None | Simple | 1 | 82 | 14 |
| Simple | Simple | 2 | 83 | 16 |
| None | Matched-feedback generated | 1 | 80 | 14 |
| Simple | Matched-feedback generated | 1 | 82 | 16 |
| None | No-new-feedback generated | 1 | 80 | 14 |
| Simple | No-new-feedback generated | 2 | 83 | 17 |

Seed 1802 succeeds in every arm. On seed 1803, neither intervention alone
completes the task; the two simple interventions together do. Replacing the late
simple intervention with the no-new-feedback generated body also succeeds, but
uses the same number of physical steps and one more state query. The matched-
feedback generated late body fails even after the early simple intervention.
Thus this diagnostic demonstrates a recovery interaction in one development
case, not a capability or cost advantage from code generation or matched feedback.

The earlier single-intervention training gives the early simple correction a
negative complete-continuation utility when all later recovery is disabled.
That correction nevertheless helps when a later recovery is available. This
motivates testing labels relative to the actual continuation policy and states
reached after prior recovery. It does not establish that such training improves
a learned controller; fixed-library controls must receive the same treatment.

Total new cost: 16 native attempts, 652 physical steps, 119 public state queries,
zero model calls, zero invalid attempts and zero unknown-cost episodes. Previous
generation and prefix training costs are additional. The diagnostic does not
change or satisfy the separate prefix-to-ten-seed expansion gate.

See the [complete audit](final-audit.json),
[frozen protocol](../../docs/recovery-sequence-diagnostic-v1.md), and
[runner and auditor](../../scripts/run_recovery_sequence_diagnostic.py).
