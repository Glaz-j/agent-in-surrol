# Batch 026: trace-linked review of seven unsuccessful attempts

The sealed batch contains 30 episodes: all 15 ActiveTrack configurations succeed;
NeedleRegrasp seed 871006 has eight successes and seven unsuccessful physical
executions. Every unsuccessful attempt has a review. No provider interruption
or missing usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds every statement
to archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `3750ecd475643d3d4596a7ef771fb2d289598c475a25cb15195e687eb73304ed`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_high | 21 | 29 | Incomplete normal return |
| cap_low | 22 | 28 | Incomplete normal return |
| cap_medium | 21 | 29 | Incomplete normal return |
| codeact_low | 50 | 0 | Unsuccessful horizon exhaustion |
| pyrua_low | 34 | 16 | Incomplete normal return |
| react_high | 33 | 17 | Incomplete normal return |
| react_low | 31 | 19 | Incomplete normal return |

The comparisons retain native online PyRUA-low under the same rules as every
other configuration. No failed attempt was replaced or rerun. Remaining steps
do not demonstrate that an alternative recovery was feasible; model-written
claims of unreachable geometry are recorded as agent assessments, not as
counterfactual proofs. Pre-release receiver holding=false alone is not treated
as decisive: the descriptions use subsequent release, retreat and recovery states.

## B0_NeedleRegrasp_s871006_cap_high_r0

- The paired approach reaches both targets at step 6; subsequent receiver hover and descent also report reached=true. Receiver closure ends at step 16 with donor holding=true and receiver holding=false.
- Donor opening at step 17 leaves both arms unheld. The paired donor retreat and closed receiver hold-position motion reach their targets at step 20 without establishing receiver holding.
- The generated code checks receiver holding and attempts a short closed-jaw lift. The lift reaches its target at step 21, but holding remains false. Lines 122-124 return before the delivery loop.
- Native task success is false with 29 steps remaining and neither arm holding. Python and finish return normally; the sole generation request completes with known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.
- The code includes feedback and local recovery; successful geometric motion does not establish successful grasp transfer. Post-release and post-lift states support the description rather than the pre-release receiver flag alone. No counterfactual recovery, reset or replacement was run.

## B0_NeedleRegrasp_s871006_cap_low_r0

- The paired approach, receiver hover and descent report reached=true. Receiver closure ends at step 16 with donor holding=true and receiver holding=false.
- Donor release at step 18 leaves both arms unheld. Donor retreat reaches its target at step 21 without establishing receiver holding.
- The generated policy reads receiver holding, attempts a small closed-jaw lift, and checks holding again. The lift reaches its target at step 22, but the receiver remains unheld. Lines 74-75 return before delivery.
- The final native verdict is false, with 28 steps remaining. Python and finish return normally; the sole generation request has known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.
- This record contains live feedback and an unsuccessful local recovery attempt. Pre-release receiver holding=false alone does not establish failure; later post-release and post-lift states do. Remaining budget does not prove recovery feasibility, and no replacement was run.

## B0_NeedleRegrasp_s871006_cap_medium_r0

- The paired approach, receiver hover and descent report reached=true. Receiver closure ends at step 15 with donor holding=true and receiver holding=false.
- After donor opening at step 17, neither arm holds the needle. Paired donor retreat and stationary closed receiver reach their targets at step 20 without establishing receiver holding.
- The program checks receiver holding, attempts a closed-jaw lift, and checks again. The lift reaches its target at step 21 but holding remains false. Lines 89-90 return before the delivery loop.
- Native success is false with 29 steps remaining and both arms unheld. Python and finish return normally; the sole generation request succeeds with known usage. This is an incomplete normal return, not horizon exhaustion or a provider error.
- Pre-release receiver holding=false alone is not treated as proof of failure. Post-release, post-retreat and post-lift states support the observed failed transfer and unsuccessful local recovery. Remaining steps do not establish that recovery was feasible; no replacement or counterfactual was run.

## B0_NeedleRegrasp_s871006_codeact_low_r0

- Receiver hover reaches its five-step limit with reached=false at step 17; the subsequent descent reports reached=true at step 21. Receiver closure ends at step 25 with donor holding=true and receiver holding=false.
- Donor release at step 27 leaves neither arm holding. The first donor retreat reaches its target at step 31; a further retreat ends at step 36 with reached=false and final_dist=0.061569898916584175. Neither establishes receiver holding.
- The next generated code tries an open-jaw receiver approach to a point derived from achieved_goal. It stops at step 43 with reached=false and final_dist=0.14191954605104842, then closes the receiver through step 45 without establishing holding.
- The same cell proceeds to an error-corrected delivery target without a holding guard. Five further steps exhaust the environment horizon at step 50; reached=false, truncated=true, and both arms remain unheld. No native success occurs.
- All eight Python turns and finish return normally. Six online requests complete with known usage and no provider failure. This is an unsuccessful physical execution with horizon exhaustion, not a service interruption.
- The trace contains live feedback and attempted recovery, but completion of the code does not establish transfer success. Pre-release receiver holding=false alone is not used as proof; post-release and later states support the description. No modified policy, reset or replacement was run.

## B0_NeedleRegrasp_s871006_pyrua_low_r0

- The paired approach reaches both targets at step 12. Receiver hover stops at step 17 with reached=false; the subsequent descent reaches its target at step 18. Receiver closure ends at step 22 with donor holding=true and receiver holding=false.
- The next cell performs a donor retreat with an open-gripper command. The retreat reaches its target at step 26, after which neither arm holds the needle. This is a release during the movement primitive, not a separately recorded set_gripper call.
- After receiving updated state, the agent attempts an open-jaw receiver approach to the refreshed grasp point. Eight steps end at step 34 with reached=false and final_dist=0.14190954605104192, while both arms remain unheld.
- The final received response calls finish with status=stuck and a handoff-failure explanation. Its assertion that the needle is below reachable workspace is the agent assessment; the record directly establishes only a failed recovery approach and early termination with 16 steps remaining.
- All five Python turns and finish return normally. Six online requests complete with known usage and no provider failure. Native task success is false, and the environment horizon is not exhausted.
- The failure is retained for native online PyRUA under the same rules as other methods. Post-retreat and post-recovery states support the description; no modified policy, reset or replacement was run.

## B0_NeedleRegrasp_s871006_react_high_r0

- The paired approach reaches both targets at step 12. Receiver hover stops at step 16 with reached=false and angle_reached=false; the following descent reaches its target at step 17.
- Receiver closure ends at step 21 with donor holding=true and receiver holding=false. A state observation follows, then donor opening at step 22 leaves neither arm holding. Donor retreat reaches its target at step 26 without establishing receiver holding.
- After observing the failed transfer, the agent attempts an open-jaw receiver recovery approach. Seven steps end at step 33 with reached=false and final_dist=0.13389954605102822. Both arms remain unheld.
- The final received response explicitly calls finish with status=failure. Its explanation that the needle is below reachable workspace is the agent assessment, not independent proof of recovery impossibility. The record supports an unsuccessful approach and termination with 17 steps remaining.
- All 16 tool turns return normally, including three think actions and finish. Sixteen online requests complete with known usage and no provider failure. This is an incomplete normal return rather than horizon exhaustion.
- Post-release and post-recovery states support the observed failure; the pre-release receiver flag alone is not treated as decisive. No alternate recovery, reset or replacement was run.

## B0_NeedleRegrasp_s871006_react_low_r0

- The paired approach reaches both targets at step 12. Receiver hover stops at step 16 with reached=false and angle_reached=false; the following descent reaches its target at step 17.
- Receiver closure at step 21 leaves donor holding=true and receiver holding=false. Donor opening at step 22 leaves neither arm holding; the donor retreat reaches its target at step 24 without establishing receiver holding.
- The agent observes the failed transfer and attempts an open-jaw receiver recovery approach. Seven steps end at step 31 with reached=false and final_dist=0.12433954605102847. Both arms remain unheld.
- The final received response explicitly calls finish with status=failure. It describes the needle as below reachable workspace; that impossibility claim is the agent assessment, not a tested counterfactual. The observed record supports an unsuccessful approach and early termination with 19 steps remaining.
- All 15 tool turns return normally, including three think actions and finish. Fifteen online requests complete with known usage and no provider failure. This is an incomplete normal return rather than horizon exhaustion.
- Post-release and post-recovery states, rather than the pre-release receiver flag alone, support the failure description. No reset, replacement or alternate recovery policy was run.

## Review scope

All seven source-linked reviews passed validation against the independently
audited sealed batch. This validates provenance and coverage, not causal
identification. The complete formal matrix and final manuscript remain unfinished.
