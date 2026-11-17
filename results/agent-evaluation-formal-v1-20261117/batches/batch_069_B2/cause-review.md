# Batch 069: complete trace-linked failure review

This B2 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs. All three unsuccessful
attempts return normally with environment steps remaining and have verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`233388eaa6e23d1f018cfaf9cfec0e2c89b5c9a277c857cb9a70c3f59d2b0bbd`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). Earlier attempts are
retained without replacement. This is partial attenuation-panel coverage.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871001, CodeAct high | 41 | 9 | Incomplete normal return |
| NeedleRegrasp 871001, CaP high | 18 | 32 | Incomplete normal return |
| NeedleRegrasp 871003, CaP high | 27 | 23 | Incomplete normal return |

The three failures have distinct trajectories. CodeAct 871001 establishes a
receiver grasp after donor release, then loses it during a received repeated
open-jaw approach and unsuccessfully attempts recovery. CaP 871001 returns before
handoff after a locally limited receiver-hover miss, with the donor still holding.
CaP 871003 reaches receiver approach and donor-retreat targets but never records
receiver holding; its closed-jaw lift remains unheld and its guard skips delivery.

Same-scene direct tools, ReAct and PyRUA succeed on both NeedleRegrasp scenes,
and CodeAct also succeeds on scene 871003. These are sampled-policy controls,
not counterfactual tests of individual parameters. The model's statement of
unreachable recovery is distinguished from recorded unsuccessful motions.
Received repeated code is independently matched to executed cells, while its
upstream model-versus-proxy origin remains unresolved. No modified controller,
deduplicated execution, horizon extension or replacement was run.

## B2_NeedleRegrasp_s871001_codeact_high_r0

The first received response repeats a state-only block without physical action. Initial paired positioning ends at step 16 with donor arm 0 still holding: donor position is not reached (final_dist=0.017294483568724508), receiver position and both angles are reached. Twelve attenuation-window commands are exposed and changed.

The third response contains two byte-identical paired correction blocks matching cells 005 and 006. The first refreshes the receiver grasp point and reaches both targets at step 17 while the donor holds. The repeat refreshes that target again and reports both positions reached with zero additional environment steps.

The fourth response contains two byte-identical receiver approach/closure and donor release blocks matching cells 007 and 008. The first receiver approach reaches at step 18; closure through step 22 remains donor-only, but donor release through step 24 establishes receiver arm 1 holding=true. The repeated block refreshes the receiver grasp point and approaches with an open gripper, reaching at step 25 while receiver holding becomes false. Repeated closure through step 29 and donor opening through step 31 leave both arms unheld.

The paired donor-retreat/receiver-recovery motion ends at step 38 with both position targets not reached (final_dist=0.002549898910582474 and 0.14190954605102632) and both arms unheld. Additional receiver closure through step 41 remains unheld. No delivery executes. Native success is false with nine steps left and no truncation.

All nine Python turns and finish return normally. Six online requests report 83,177 tokens with complete usage and no provider failure. This is an incomplete normal return after successful receiver acquisition, loss during a received repeated open-jaw approach, and unsuccessful recovery. Repeated blocks are already in received responses; model-versus-proxy origin remains unresolved. The agent claims the needle is below reachable workspace, but sampled failed motions do not prove global unreachability. No alternative controller, deduplicated execution or replacement was run.

## B2_NeedleRegrasp_s871001_cap_high_r0

The initial paired open-receiver/closed-donor positioning reaches both position and angle targets at environment step 13 while donor arm 0 holds and receiver arm 1 remains unheld. Twelve attenuation-window commands are exposed and changed.

The policy refreshes the receiver grasp point and requests an open-jaw hover using a five-step local limit. That motion ends at step 18 with reached=false and final_dist=0.008732951168082738, while its angle is reached and the donor still holds. The explicit guard at lines 72-74 returns before receiver descent, receiver closure, donor release or delivery. The execution output says Receiving hover was not reached.

The program and finish return normally with native success=false, 32 steps remaining and no truncation. One policy-generation request reports 13,272 tokens with complete usage, no helper-generation/outer-repair request and no provider failure. This is an incomplete normal return before handoff, rather than grasp loss, horizon exhaustion or service failure. The unused environment budget does not prove that an untested continuation would succeed; no modified policy or replacement was run.

## B2_NeedleRegrasp_s871003_cap_high_r0

The initial paired positioning reaches both targets at step 13 with donor arm 0 holding and receiver arm 1 unheld. A paired center correction reaches both targets at step 16 while the donor retains the needle. Twelve attenuation-window commands are exposed and changed.

The receiver hover and descent reach at steps 19 and 20. Receiver closure through step 23 leaves donor-only holding. The policy then opens and withdraws the donor along -x while maintaining the receiver closed; both motion targets reach at step 26, but both arms become unheld. No sampled primitive-end state establishes receiver holding in this attempt.

The conditional closed-jaw receiver lift reaches at step 27 while still unheld. The receiver-holding guard at lines 127-129 returns before the goal-delivery loop at line 131 onward. Native success is false with 23 steps remaining and no truncation. Reached geometric motion targets do not establish a completed handoff.

The single Python policy turn and finish return normally. One policy-generation request reports 13,263 tokens with complete usage, no helper-generation/outer-repair request and no provider failure. This is an incomplete normal return after donor release and unsuccessful receiver acquisition/recovery, distinct from the other scene's pre-handoff hover guard. No modified policy or replacement was run, and remaining steps do not prove successful recoverability.
