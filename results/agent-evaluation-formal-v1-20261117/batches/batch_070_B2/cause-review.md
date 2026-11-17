# Batch 070: complete trace-linked failure review

This B2 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
There is no host/provider interruption or unknown usage. All three unsuccessful
attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`5964e130f8b6046b4691a3743b83ba5b5d948e083fc78c68135af7ee44484114`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). Every case carries the registered
[source-amendment receipts](../../amendments/README.md). No earlier attempt is
replaced. This is partial attenuation-panel coverage.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871009, Direct tools high | 40 | 10 | Incomplete normal return |
| BiPegTransfer 871009, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871004, CaP high | 12 | 38 | Incomplete normal return |

The three trajectories differ. The direct-tool attempt on scene 871009 makes
two unsuccessful donor grasp attempts and returns at step 40 without a sampled
grasp. The CodeAct attempt establishes pickup and receiver handoff, reaches
delivery, releases, and exhausts the horizon with native success still false.
CaP on scene 871004 returns through its initial donor-approach guard at step 12,
before any pickup.

The CodeAct failure contains a repeated state-only observation block but no
byte-identical repeated physical-action block in its received responses. All
eleven received execute blocks map to the executed cells. Its unsuccessful
placement must not be explained by the destructive repeated-handoff mechanism
observed in other episodes. The model's settling explanation is separated from
the recorded horizon endpoint.

Same-scene CaP, ReAct and PyRUA succeed on scene 871009. Direct tools, CodeAct,
ReAct and PyRUA succeed on scene 871004. These sampled-policy controls do not
isolate causal effects of individual parameters, service transformations or
attenuation. The direct agent's remaining-budget explanation is not a proven
lower bound. No altered controller, deduplicated policy, horizon extension or
replacement execution was run.

## B2_BiPegTransfer_s871009_direct_high_r0

The first paired open-jaw approach ends at step 8 with both position targets not reached but both angles reached. Paired donor descent ends at step 14 with donor position not reached (final_dist=0.012255522037678575). A further donor approach ends at step 17 with both position and angle not reached (final_dist=0.001675442054323708, angle_error=0.1012099044498127). Twelve attenuation-window commands are exposed and changed.

First donor closure through step 20 remains unheld, and the closed-jaw lift reaches at step 25 while unheld. The agent refreshes state and retries an open-jaw descent, which ends at step 29 with position and angle not reached (final_dist=0.005269891955576582, angle_error=0.2746759295599501). A position-only correction with no requested target angle reaches at step 30 using tol=0.0015; this does not verify alignment to the earlier requested yaw.

Second donor closure through step 34 remains unheld. The following lift reaches at step 37 and a closed-jaw move toward the handoff reaches at step 40, both while unheld. No sampled primitive-end state establishes donor or receiver holding. No receiver grasp or goal-delivery command executes.

The agent explicitly finishes with failure at step 40 of 50. Native success is false with ten steps left and no truncation. All fourteen primitive/observation turns and finish return normally. Fifteen online requests report 194,129 tokens with complete usage and no provider failure. This is an incomplete normal return after unsuccessful initial pickup and retry, rather than horizon exhaustion or service failure. The model claims insufficient remaining budget for another pickup, handoff and delivery; this is not an independently proved lower bound on all alternative policies. No modified controller or replacement was run.

## B2_BiPegTransfer_s871009_codeact_high_r0

The first response contains three state-only blocks, including a byte-identical repeated observation block. All eleven received execute blocks map in order to the eleven executed Python cells. No byte-identical physical-action block is repeated in these received responses; this failure does not follow the destructive repeated-handoff pattern found in other attempts.

The paired initial approach ends at step 9 with receiver position not reached but donor position and both angles reached. Donor descent reaches at step 14; closure through step 17 remains unheld, but closed-jaw lift reaches at step 22 with donor arm 1 holding=true. Carry reaches at step 27 while donor holding persists. Twelve attenuation-window commands are exposed and changed.

Receiver hover and descent reach at steps 29 and 31; receiver closure through step 34 leaves donor-only holding, and donor release through step 36 establishes receiver arm 0 holding=true. The paired receiver-delivery/donor-retreat motion reaches both targets at step 43 with receiver holding=true. Delivery sets tip x/y directly from the then-current place_point and retains the current tip height, as recorded in cell 010.

Receiver opening for six steps ends at step 49 with native success=false and goal_dist=0.07217. An additional one-step opening exhausts the horizon at step 50 with both arms unheld, native success=false and goal_dist=0.07218. The model describes unsuccessful settling onto the target peg; the trace establishes unsuccessful final placement by the horizon, not what a longer or different release would achieve.

All eleven Python turns and finish return normally. Seven online requests report 102,836 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after successful donor pickup, receiver handoff and reached delivery motion, distinct from the paired direct-tool attempt that never records a grasp. No extended-horizon, modified-placement or replacement execution was run.

## B2_BiPegTransfer_s871004_cap_high_r0

The only physical primitive is the initial paired open-jaw approach with a 12-step local limit. It ends at environment step 12 with both position targets not reached: receiver final_dist=0.0076502264907659205 and donor final_dist=0.0048343693086583955. Both requested angles are reached and both arms remain unheld. All twelve attenuation-window commands are exposed and changed.

The explicit approach.second.reached guard at lines 86-87 returns before donor descent, closure, lift, handoff or delivery. Later pickup-retry and delivery code exists in the generated policy but is not reached in this execution. The policy output contains only the initial approach message and no execution error.

The single Python policy turn and finish return normally at step 12 of 50. Native success is false with 38 steps remaining and no truncation. One policy-generation request reports 13,179 tokens with complete usage, no helper-generation/outer-repair request and no provider failure. This is an incomplete normal return after the initial approach guard, not horizon exhaustion or a service failure. Unused steps do not prove successful recovery by an untested continuation; no modified policy or replacement was run.
