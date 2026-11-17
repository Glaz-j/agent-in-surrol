# Batch 072: complete trace-linked failure review

This B2 batch contains 30 attempts over six registered scenes at requested
high effort: **24 native successes and six unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs. All six unsuccessful
attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`d507f91c73f46dc3edc685830525b3ff7766efd6eecd5bd650746db4228ebe7e`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). Every case carries the registered
[source-amendment receipts](../../amendments/README.md). No earlier attempt is
replaced. This is partial attenuation-panel coverage.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871001, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871001, Native PyRUA high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871001, ReAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871001, Direct tools high | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedlePick 871009, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedlePick 871009, CaP high | 12 | 38 | Incomplete normal return |

On BiPegTransfer 871001, direct tools, ReAct, CodeAct and native PyRUA fail
arm-1 pickup, then successfully acquire using arm 0 directly and attempt
placement. They exhaust the horizon after release without native success.
These paths do not contain an established donor-to-receiver handoff. The
CodeAct received responses contain no byte-identical repeated physical-action
block, so destructive repeated handoff is not an explanation for that attempt.

The [native predicate review](../../../agent-evaluation-native-predicate-review-v1-20261118/README.md)
binds four frozen source files and all five same-scene endpoints. Native
BiPegTransfer checks object XY and height, without separately scoring a handoff
sequence. All four unsuccessful endpoints miss height tolerance; PyRUA also
misses XY tolerance. CaP succeeds on this same scene. This identifies failed
endpoint conditions, without establishing the physical cause of placement
failure or what additional settling time would achieve. No scoring is changed.

On NeedlePick 871009, CodeAct first establishes holding, then a received
byte-identical repeated pickup reopens and descends, losing holding and
exhausting the horizon during closure before goal transport. CaP returns at
its initial hover guard at step 12, before grasping, with 38 steps remaining.
Same-scene direct tools, ReAct and PyRUA succeed.

These are sampled-policy comparisons, not counterfactual tests of individual
parameters or service transformations. Model explanations are kept separate
from observed outcomes. No altered controller, deduplicated execution, horizon
extension or replacement was run.

## B2_BiPegTransfer_s871001_codeact_high_r0

The initial paired open-jaw approach ends at step 9 with both position targets not reached but both requested angles reached. Arm-1 descent reaches at step 15, closure through step 18 is unheld, and the subsequent closed-jaw lift reaches at step 23 while arm 1 remains unheld. No sampled primitive-end state establishes arm-1 holding. Twelve attenuation-window commands are exposed and changed.

The agent changes strategy and approaches the current arm-0 grasp point directly rather than executing a donor-to-receiver handoff. This arm-0 motion reaches at step 29, closure through step 33 remains unheld, and closed-jaw lift reaches at step 37 with arm-0 holding=true. This is alternative arm-0 source acquisition after failed arm-1 pickup, not successful inter-arm transfer.

Arm-0 transport to the current place_point x/y reaches at step 44 while holding=true. Five steps of opening end at step 49 with native success=false, and one additional opening step exhausts the horizon at step 50 with both arms unheld and native success=false. The model attributes the failure to settling, but no longer-horizon or altered-placement execution was tested.

All ten received execute blocks map in order to ten executed Python cells. No byte-identical physical-action block repeats in those responses; multiple state-only blocks do not imply destructive repeated handoff. All ten Python turns and finish return normally. Seven online requests report 96,288 tokens with complete usage and no provider failure.

This is unsuccessful horizon exhaustion after failed arm-1 pickup, successful alternative arm-0 pickup, reached transport and unsuccessful final release. It is distinct from failures in which an established receiver grasp is lost during a repeated approach. Native criteria are retained without post-hoc intermediate-handoff scoring, and no modified controller, extended horizon or replacement was run.

## B2_BiPegTransfer_s871001_pyrua_high_r0

The initial paired open-jaw approach ends at step 9 with both position targets not reached but both requested angles reached. Arm-1 descent reaches at step 15, closure through step 18 remains unheld, and the closed-jaw lift reaches at step 23 while arm 1 remains unheld. No sampled primitive-end state establishes arm-1 holding. Twelve attenuation-window commands are exposed and changed.

The native online agent refreshes arm-0 state and approaches its current source grasp point directly, reaching at step 28. Arm-0 closure through step 31 is unheld, but the closed-jaw lift reaches at step 36 with holding=true. This is alternative arm-0 source acquisition after failed arm-1 pickup, rather than a donor-to-receiver handoff.

Arm-0 transport to the current place_point x/y at fixed height reaches at step 44 while holding=true. Opening for six steps exhausts the horizon at step 50 with both arms unheld and native success=false. The agent explicitly finishes with failure. Its settling explanation is not an independently tested statement about an extended horizon or different placement.

All seven Python turns and finish return normally. Eight online requests report 105,388 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after failed initial pickup, successful alternative-arm pickup and reached transport, followed by unsuccessful release. It is not a fixed-program replay, a provider interruption or an early-return guard failure. The original native criterion is retained without post-hoc intermediate-handoff scoring; no modified controller, longer horizon or replacement was run.

## B2_BiPegTransfer_s871001_react_high_r0

The initial paired open-jaw approach ends at step 10 with both position targets not reached but both requested angles reached. Arm-1 descent reaches its position at step 17 while angle_reached=false (angle_error=0.13336620189199344). Closure through step 20 is unheld, and closed-jaw lift reaches at step 26 while arm 1 remains unheld. No sampled primitive-end state establishes arm-1 holding. Twelve attenuation-window commands are exposed and changed.

After fresh observations and a visible planning action, the agent approaches the arm-0 source grasp point directly, reaching at step 31. Closure through step 34 remains unheld. The closed-jaw arm-0 lift ends at step 39 with reached=false and final_dist=0.0011007340803611263, but arm-0 holding=true is established. This is successful alternative arm-0 acquisition despite an incomplete local lift target, not a donor-to-receiver handoff.

Arm-0 transport reaches at step 46 using tol=0.003 while holding=true. Opening for the final four steps exhausts the horizon at step 50 with both arms unheld and native success=false (goal_dist=0.07209). The agent explicitly finishes with failure. Its settling explanation is separate from what a longer or different release would achieve.

All sixteen observation/planning/primitive turns and finish return normally. The trace includes two explicit think actions that advance no simulator steps; seventeen online requests report 220,646 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after failed arm-1 pickup, alternative arm-0 acquisition, reached transport and unsuccessful final release. Native criteria are unchanged; no modified controller, extended horizon or replacement was run.

## B2_BiPegTransfer_s871001_direct_high_r0

The initial paired open-jaw approach ends at step 8 with both position targets not reached but both requested angles reached. A paired donor descent still misses arm-1 position at step 14 (final_dist=0.011003938496047042). A further arm-1 approach reaches position at step 17 while angle_reached=false (angle_error=0.1396799422085655). Closure through step 20 is unheld and lift reaches at step 26 while arm 1 remains unheld. Twelve attenuation-window commands are exposed and changed.

The agent refreshes state and changes to direct arm-0 source acquisition. Its approach reaches at step 30, closure through step 34 remains unheld, and closed-jaw lift reaches at step 40 with arm-0 holding=true. No sampled primitive-end state establishes arm-1 holding, and no donor-to-receiver handoff executes.

Arm-0 transport uses tol=0.003 and reports reached=true at step 45 with final_dist=0.002482542315351381 while holding=true. Opening for the final five steps exhausts the horizon at step 50 with both arms unheld, native success=false and goal_dist=0.072. The model describes insufficient settling before the native predicate; the trace does not establish what a longer or different placement would achieve.

All fourteen primitive/observation turns and finish return normally. Fifteen online requests report 193,510 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after failed arm-1 pickup, successful alternative arm-0 pickup and reached transport, followed by unsuccessful release. The native criterion is unchanged; no modified controller, extended horizon or replacement was run.

## B2_NeedlePick_s871009_codeact_high_r0

The initial hover reaches at environment step 13. The second completed response contains two byte-identical descent/closure/lift blocks matching cells 002 and 003. The first descent reaches at step 22, closure through step 26 is unheld, and closed-jaw lift reaches at step 35 with holding=true. Twelve attenuation-window commands are exposed and changed.

The repeated block descends to the stored original grasp target with an open gripper, reaching at step 47 while holding becomes false. The requested four-step closure executes the final three available steps and ends at step 50 while unheld and truncated. No subsequent lift, goal transport or release primitive is recorded. Native success is false.

All three Python turns and finish return normally. Three online requests report 34,526 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after successful initial acquisition followed by a received repeated open-jaw descent and unsuccessful closure, distinct from the BiPegTransfer alternative-arm placement failures in the same batch. Repetition is present in the received service payload; model-versus-proxy origin remains unresolved. No deduplicated policy, horizon extension or replacement was run.

## B2_NeedlePick_s871009_cap_high_r0

The only physical primitive is the initial open-jaw hover with a twelve-step local limit. It ends at step 12 with reached=false and final_dist=0.005243110031628654, while the requested angle is reached and holding=false. All twelve attenuation-window commands are exposed and changed.

The generated policy contains a two-attempt pickup loop, but its initial hover guard at lines 46-48 returns from the policy before descent, closure or another loop iteration. The execution output reports Approach 1 and Hover not reached, with no code error. Later lifting and goal-correction code exists but is not executed.

The single Python policy turn and finish return normally. Native success is false with 38 steps remaining and no truncation. One policy-generation request reports 11,523 tokens with complete usage, no helper-generation/outer-repair request and no provider failure. This is an incomplete normal return at the hover guard, distinct from the paired CodeAct horizon exhaustion after repeated pickup. No modified controller, longer local motion or replacement was run; unused steps do not establish successful recoverability.
