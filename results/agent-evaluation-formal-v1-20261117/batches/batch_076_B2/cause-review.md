# Batch 076: complete trace-linked failure review

This attenuation batch contains 30 attempts: **26 native successes and four unsuccessful physical executions**. No host/provider interruption or unknown usage occurs. All four unsuccessful attempts have source-verified manual reviews. All four are incomplete normal returns with steps remaining, not horizon exhaustions.

The [validated review JSON](cause-review.json) has SHA256
`01a89d914bdf6939991ab34bb8197a14b193838ea26e9df4b60e6bbddac0cd34`. See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz). This is partial B2 coverage, not a complete-panel ranking.

| Configuration | Steps | Remaining | Recorded ending |
|---|---:|---:|---|
| NeedleRegrasp 871005, CaP high | 35 | 15 | Unsuccessful handoff; recovery hover misses and guard returns |
| NeedleRegrasp 871007, CaP high | 26 | 24 | Unsuccessful handoff; extra closure and reached lift remain unheld |
| NeedleRegrasp 871006, CaP high | 28 | 22 | Unsuccessful handoff; reached closed-jaw lift remains unheld |
| NeedleRegrasp 871006, Direct tools high | 30 | 20 | Receiver approach misses position/pitch; release and retreat remain unheld; model finishes |

The three CaP policies contain state feedback and local recovery, but the recovery paths differ. Seed 871005 stops when a recovery approach does not reach its target. In seeds 871007 and 871006 all executed local motions report reached, yet receiver holding is never established at the sampled endpoints. All three return before goal delivery. Motion convergence, successful program return and benchmark completion are distinct.

The direct-tool attempt on 871006 includes receiver approach corrections that miss requested pitch. Its later contact descent uses looser position tolerance and no angle target; that return does not demonstrate restoration of the earlier missed pitch. After donor opening and retreat, both arms are unheld and the agent finishes without further receiver recovery or delivery.

Other four methods succeed on seeds 871005 and 871007. On seed 871006, ReAct, CodeAct and native online PyRUA succeed, while direct tools and CaP do not. These are independently generated policies, not counterfactual tests of offsets, orientation, donor release or a particular recovery. No controller change, extended motion, horizon extension or replacement was run. Unused steps do not establish recoverability; model explanations remain separate from recorded observations.

## B2_NeedleRegrasp_s871005_cap_high_r0

The initial paired handoff approach reaches both position targets and requested pitches at step 13 with donor arm 0 holding and receiver arm 1 unheld. Twelve attenuation-window commands are exposed and changed. A live-state receiver hover correction misses at step 18 but the second correction reaches at step 19; receiver contact descent then reaches at step 20.

Receiver closure through step 24 remains unheld while donor holding persists. Donor opening through step 26 leaves both arms unheld. Paired donor retreat and closed-jaw receiver hold reach both targets at step 30, but both arms remain unheld. The sampled states after donor release and retreat therefore do not establish a receiver handoff; the closure flag alone is not used as the failure indicator.

The policy detects that the receiver is unheld and enters its code-internal recovery branch. It opens receiver jaws through step 31, refreshes the needle grasp point, and attempts a four-step recovery hover. This ends at step 35 with reached=false and final_dist=0.19561656586653992, with neither arm holding. The guard at lines 121-123 returns before recovery contact descent, closure, lift or goal delivery.

The single Python policy turn and finish return normally with no execution error. Native success is false with 15 steps remaining, goal_dist=0.36959 and no truncation. One policy-generation request reports 13,062 tokens with complete usage, no helper-generation or outer-repair request, and no provider interruption. This is an incomplete normal return after unsuccessful receiver acquisition, donor release and an unsuccessful recovery approach, not horizon exhaustion or absence of feedback/recovery code.

Direct tools, ReAct, CodeAct and native online PyRUA succeed on this same initial scene under the registered intervention. Their separately generated policies do not isolate the effect of receiver offsets, donor release or local motion limits. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_NeedleRegrasp_s871007_cap_high_r0

The initial paired handoff approach reaches both positions and requested pitches at step 11, with donor arm 0 holding and receiver arm 1 unheld. Live-state receiver hover and contact descent reach at steps 16 and 17. All twelve attenuation-window commands are exposed and changed. All executed motion primitives in this trajectory report reached=true.

Receiver closure through step 20 leaves the receiver unheld while the donor still holds. Combined donor opening/retreat and closed-jaw receiver hold reach both targets at step 23, leaving both arms unheld. No sampled primitive-end state establishes receiver holding. Handoff is assessed after donor release as well as at receiver closure, rather than inferred from the closure flag alone.

The policy explicitly checks receiver holding and executes a local retry: two further closed-jaw steps reach step 25 without holding, followed by a closed-jaw lift reaching its motion target at step 26 while both arms remain unheld. The guard at lines 137-139 prints Handoff did not establish a receiving-arm grasp and returns before goal transport. This differs from the paired task seed 871005 failure where the recovery-hover target is not reached.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 24 steps remaining, goal_dist=0.35833 and no truncation. One policy-generation request reports 13,021 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after unsuccessful handoff and unsuccessful local close/lift retry, despite reached motion targets; it is not horizon exhaustion or absence of feedback/retry code.

ReAct succeeds on the same initial scene under the registered intervention. Separately generated policies do not isolate the effect of receiver offsets, donor release or the particular retry. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_NeedleRegrasp_s871006_cap_high_r0

The initial paired handoff approach reaches both position targets and requested pitches at step 13, with donor arm 0 holding and receiver arm 1 unheld. Live-state receiver hover and contact descent reach at steps 18 and 19. Twelve attenuation-window commands are exposed and changed. All executed motion primitives report reached=true, but that does not establish a grasp.

Receiver closure through step 23 leaves only the donor holding. A separate one-step donor opening ends at step 24 with both arms unheld. Paired donor retreat and closed-jaw receiver hold reach both targets at step 27, still with neither arm holding. No sampled primitive-end state establishes a receiver grasp, including those after donor release and retreat.

The policy detects the unheld receiver and attempts a small closed-jaw lift, reaching its motion target at step 28 while both arms remain unheld. The holding guard at lines 113-115 reports no established receiver grasp and returns before goal delivery. Unlike the seed 871007 policy, this branch does not execute an additional explicit closure before lifting; unlike seed 871005, its final recovery motion reaches its local target.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 22 steps remaining, goal_dist=0.38877 and no truncation. One policy-generation request reports 12,397 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after unsuccessful handoff and an unsuccessful closed-jaw lift retry, despite geometric motion convergence.

These source-linked observations do not isolate the physical effect of receiver offsets, donor release or the lift retry. The generated comment about activating a contact grasp is a policy rationale, not evidence that a receiver constraint formed. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_NeedleRegrasp_s871006_direct_high_r0

The first paired approach ends at step 14 with donor position not reached, receiver position reached and both requested pitches reached; donor holding persists. Twelve attenuation-window commands are exposed and changed. A paired correction through step 20 reaches donor position and pitch, but receiver position and pitch both remain not reached.

A further receiver hover correction ends at step 23 with position reached=false (final_dist=0.0015450600449347799) and angle_reached=false (angle_error=0.04832761328374513). The following contact descent reaches at step 24 under explicit position tolerance 0.002, with target_angle=None. Its reported angle_reached=true does not establish that the previously missed requested pitch has been restored.

Receiver closure through step 27 leaves donor holding and receiver unheld. One-step donor opening leaves both arms unheld at step 28. An open-jaw donor retreat reaches its target at step 30, with both arms still unheld. No sampled primitive-end state establishes receiver holding, including after donor release. No receiver regrasp or goal transport follows the release/retreat; a state observation is followed by a model failure finish.

All twelve state/physical tool turns and finish return normally. Native success is false with 20 steps remaining, goal_dist=0.32204 and no truncation. Thirteen online requests report 165,832 tokens with complete usage and no provider interruption. This is an incomplete online normal return after failed handoff, distinct from CaP seed 871006, whose local motions all reach but whose post-release lift also remains unheld.

The received finish attributes failure to unsecured receiver grasp and a falling needle. The review relies on recorded holding, motion outcomes and native verdict rather than treating the model explanation as a counterfactual diagnosis. No modified policy, restored-orientation trial, extended motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.
