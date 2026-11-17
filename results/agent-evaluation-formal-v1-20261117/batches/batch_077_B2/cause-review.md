# Batch 077: complete trace-linked failure review

This attenuation batch contains 30 attempts: **27 native successes and three unsuccessful physical executions**. No host/provider interruption or unknown usage occurs. All three failures are incomplete normal returns with environment steps remaining, and have source-verified manual reviews.

The [validated review JSON](cause-review.json) has SHA256
`9f92db179ea0904f83ba7ade5799a1d2a5b613f030ebc5d1b7523547b83d26d1`. See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz). This is partial B2 coverage, not a complete-panel ranking.

| Configuration | Steps | Remaining | Recorded ending |
|---|---:|---:|---|
| NeedleRegrasp 871002, Direct tools high | 35 | 15 | Receiver retry remains unheld; donor release and failed retreat; model failure finish |
| NeedleRegrasp 871002, CaP high | 34 | 16 | Failed handoff; unheld test lift; recovery hover and contact descent miss; guard returns |
| BiPegTransfer 871008, CaP high | 16 | 34 | Initial donor approach and correction miss; guard returns before first closure |

The NeedleRegrasp direct-tool trajectory retries receiver acquisition before donor release, but neither closure establishes sampled receiver holding. It later opens the donor, attempts retreat, observes state and finishes. Several position corrections use no angle target; their angle_reached returns do not establish restoration of earlier missed pitch. One retry explicitly reaches position while requested pitch remains not reached.

The same-scene CaP policy instead reaches the initial approach motions, releases the donor, performs a reached but unheld lift, then opens the jaws and attempts live-point reacquisition. Both recovery hover and contact descent miss; the contact guard returns before recovery closure. CodeAct, ReAct and native online PyRUA succeed on this same initial scene.

The BiPegTransfer CaP trajectory stops earlier, before any grasp attempt: the donor's first descent and two-step correction miss their position targets. The first descent also misses requested yaw, while the correction has no angle target. The guard returns with 34 steps remaining. All other four methods succeed on that scene. This is distinct from unsuccessful handoff or final placement.

All attempts retain the registered source-amendment receipts. These separately generated policies do not isolate the causal effects of individual pose targets, donor release or local budgets. No controller change, restored-orientation test, extended motion, horizon extension or replacement was run. Unused steps do not establish recoverability, and model explanations remain separate from recorded outcomes.

## B2_NeedleRegrasp_s871002_direct_high_r0

The initial paired approach ends at step 12 with both position targets not reached, both requested pitches reached and donor holding retained. Twelve attenuation-window commands are exposed and changed. A paired correction through step 18 still misses both position targets and both requested pitches.

The following receiver hover and contact descent reach at steps 19 and 20 under explicit position tolerances 0.002 and 0.0015, with target_angle=None. Their angle_reached=true returns do not establish restoration of the previously missed pitch. Receiver closure through step 24 remains unheld while donor holding persists.

The agent refreshes state and retries receiver approach before donor release. Its open-jaw hover reaches position under tolerance 0.002 at step 26 but requested pitch remains not reached (angle_error=0.04143206637549435). A no-angle-target contact descent reaches at step 27, and another closure through step 30 still leaves only the donor holding. Thus a receiver retry is present, but no sampled primitive-end state establishes receiver holding.

Donor opening at step 31 leaves both arms unheld. The following donor retreat exhausts its four-step local limit at step 35 with reached=false and final_dist=0.004199899024423041 under tolerance 0.003. A state observation is followed by a model failure finish, with no further receiver regrasp or goal transport. Native success is false with 15 steps remaining, goal_dist=0.46861 and no truncation.

All sixteen state/physical tool turns and finish return normally. Seventeen online requests report 224,781 tokens with complete usage and no provider interruption. This is an incomplete online normal return after unsuccessful receiver acquisition despite a pre-release retry, donor release and an unsuccessful local retreat, not horizon exhaustion. The finish explanation about a falling needle is kept separate from recorded holding, motion and native observations. No changed policy, restored-orientation trial, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_NeedleRegrasp_s871002_cap_high_r0

The initial paired approach reaches both position targets and requested pitches at step 11 while donor arm 0 holds and receiver arm 1 is unheld. Live-state receiver hover and contact descent reach at steps 16 and 17. Twelve attenuation-window commands are exposed and changed.

Receiver closure through step 21 leaves only donor holding. One-step donor opening leaves both arms unheld at step 22. Paired donor retreat and closed-jaw receiver hold reach at step 25 with neither arm holding. A short closed-jaw receiver lift reaches its local target at step 27 but remains unheld; no sampled primitive-end state establishes receiver holding.

The policy explicitly enters a live-point reacquisition branch, opens receiver jaws through step 28, and refreshes the grasp point. Its three-step recovery hover ends at step 31 with reached=false and final_dist=0.24097121212892933. The policy checks only episode activity after that hover and proceeds to a three-step contact descent, which also misses at step 34 (final_dist=0.20428890625044469). The guard at lines 123-124 returns before recovery closure, recovery lift or goal delivery.

The single Python policy turn and finish return normally, without an execution error. Native success is false with 16 steps remaining, goal_dist=0.382 and no truncation. One policy-generation request reports 12,847 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return after failed handoff, a reached but unheld test lift, and unsuccessful open-jaw recovery hover/contact motions. Feedback and recovery are present, but do not complete the task.

CodeAct, ReAct and native online PyRUA succeed on this same initial scene, while direct tools also fail through a different online sequence. These separately generated policies do not isolate the effects of geometry, orientation, donor release or local motion budgets. No modified policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.

## B2_BiPegTransfer_s871008_cap_high_r0

The initial paired open-jaw approach ends at step 9 with both position targets not reached. Receiver arm 0 reaches its requested yaw, while donor arm 1 does not. Both arms remain unheld. Twelve attenuation-window commands are exposed and changed across the executed trajectory.

The donor then descends toward the refreshed source grasp point for five steps. At step 14 it misses both position (final_dist=0.0023882307210215297) and requested yaw (angle_error=-0.39571107645329384), remaining unheld. A two-step open-jaw local correction uses no target angle and also misses position at step 16 (final_dist=0.007912345566118164). Its angle_reached=true is not evidence that the earlier missed yaw was restored.

The guard at lines 92-95 returns from transfer after the second unsuccessful donor descent. No gripper closure, source pickup, lift, handoff or goal placement executes. Both arms remain unheld. The policy contains later feedback and retry branches, but they are not reached.

The single Python policy turn and finish return normally, without an execution error. Final output reports success=False at step 16, with native goal_dist=0.48011, 34 steps remaining and no truncation. One policy-generation request reports 13,044 tokens with complete usage, no helper-generation or outer-repair request and no provider interruption. This is an incomplete normal return before source pickup, distinct from the two NeedleRegrasp failures in this batch after donor release.

CodeAct, ReAct and native online PyRUA succeed on this same initial scene. These separately generated policies do not isolate the effect of local motion limits or yaw alignment. No modified policy, restored-orientation trial, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.
