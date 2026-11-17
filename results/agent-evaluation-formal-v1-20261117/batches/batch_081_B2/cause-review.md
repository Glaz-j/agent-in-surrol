# Batch 081: complete trace-linked review

This batch contains **30 registered attempts and 26 confirmed benchmark completions**. Infrastructure interruptions: 1; unknown native verdicts: 0. Every unsuccessful or unknown attempt is retained and reviewed below.

The [validated review JSON](cause-review.json) has SHA256 `84fd492061f4eff17eca461db95c8e15f545b8786017ddb96940f0d1fa774c17`. See [batch findings](findings.md), [sealed evidence](evidence.tar.gz), and the [scoring contracts](../../../agent-evaluation-score-contract-v1-20261118/README.md). This batch alone does not establish a full-panel ranking.

The ReAct service interruption is reviewed separately in the [continuation decision](../../../agent-evaluation-service-review-batch081-v1-20261118/README.md). All 407 previously attempted case files remained byte-identical after the 22 never-attempted cases resumed. No attempted case was replaced.

## B2_NeedleRegrasp_s871000_codeact_high_r0

Environment steps: 42; remaining: 8; native verdict: False.

The first received response contains two byte-identical state-only blocks, matching cells 001 and 002; these are not repeated physical actions. The single initial paired approach in cell 003 reaches both positions and requested pitches at step 14, with the initially holding donor arm 0 retaining the needle and receiver arm 1 unheld. Twelve attenuation-window commands are exposed and changed.

The third response contains two byte-identical handoff blocks, matching cells 004 and 005, each refreshing the current receiver grasp point. The first descent reaches position and requested pitch at step 15, closure through step 19 leaves only donor holding, and donor opening through step 20 leaves both arms unheld. The repeated descent reaches at step 21, closure through step 25 and repeated donor opening through step 26 remain unheld. No sampled endpoint establishes receiver holding before or after repetition, so this is not recorded destruction of an established receiver grasp.

The fourth response contains two byte-identical recovery blocks matching cells 006 and 007. Each refreshes state, sets the receiver recovery target from the scored point plus an x offset, and recomputes donor retreat relative to the current donor tip. The first paired recovery ends at step 34 with donor retreat reached but receiver position not reached (final_dist=0.141909546051043). The repeated block changes the donor retreat target and ends at step 42 with both positions not reached; receiver final_dist remains 0.141909546051043 and donor final_dist is 0.037149898918082354. Both grippers are commanded open in recovery; no later closure or goal transport executes.

All seven received execute blocks map exactly and in order to seven normally returning Python cells; finish also returns normally. Native success is false at step 42 with eight steps left, goal_dist=0.27695 and no truncation. Five online requests report 65,216 tokens with complete usage and no provider interruption. This is an incomplete normal return after failed receiver handoff and unsuccessful open-jaw recovery, not horizon exhaustion.

The finish asserts that the needle is below reachable workspace. The review records failed local targets and endpoints without treating one controller trajectory or the model assertion as a general feasibility proof. Native online PyRUA succeeds on the same initial scene. Received repetition has unresolved model-versus-proxy origin; no deduplicated controller, alternative recovery, extended motion, horizon extension or replacement was run.

## B2_NeedleRegrasp_s871000_react_high_r0

Environment steps: 22; remaining: 28; native verdict: False.

Ten online requests completed before request 011 returned HTTP 408 request_timeout after 3.5647177940118127 seconds. Its body reports a stream disconnected before response.completed; no usage was reported for this request. Known usage across the first ten requests is 123,887 tokens. Client records do not identify the underlying upstream cause.

The episode executed 22 physical steps. The final donor opening ends with arm 0 unheld and receiver arm 1 holding the needle, native success false, 28 steps remaining and no truncation. No finish action executes. This interrupted trajectory is not classified as an incomplete normal return or horizon exhaustion and cannot establish the outcome of continued control.

One visible think action consumes zero physical steps. The dispatcher stops after this attempt. A separately metered non-scene high-effort OK diagnostic succeeds; only never-attempted cases are authorized for continuation. No formal replacement or policy change occurs.

## B2_NeedleRegrasp_s871000_cap_high_r0

Environment steps: 27; remaining: 23; native verdict: False.

The single policy-generation request reports 12,628 tokens with complete usage and no provider interruption. The policy and finish return normally at step 27 with 23 steps remaining, native success false and no truncation. No recursive helper-generation request occurs; local helper definitions and feedback checks are present inside the generated policy.

The initially holding donor retains the needle through paired approach at step 11, receiver hover at step 16 and contact at step 17. All these motions reach position and requested pitch. Receiver closure through step 21 leaves only donor holding; donor opening through step 23 leaves both arms unheld. The subsequent paired donor retreat reaches both targets at step 26 and remains unheld. This is not a pre-release constraint-only failure inference: the later retreat and lift are also inspected.

The closed receiver lift reaches its target at step 27 while both arms remain unheld. The guard at lines 113–115 prints that receiver grasp did not activate and returns before the goal-delivery loop. Final goal_dist is 0.37169. This is an incomplete normal return following unsuccessful handoff and lift, not local motion failure or exhausted environment horizon.

The same-scene native online PyRUA attempt succeeds. This descriptive review does not establish that any alternative grasp, additional recovery or remaining-step use would succeed. No replacement, extended horizon or controller modification was run.

## B2_PegTransfer_s871009_codeact_high_r0

Environment steps: 50; remaining: 0; native verdict: False.

Three online requests report 35,980 tokens with complete usage and no provider interruption. Four Python turns and finish return normally; the physical trajectory exhausts the 50-step horizon with native success false. All four received execute blocks map exactly and in order to the four executed cells.

The first response contains two differently formatted approach blocks, not byte-identical blocks. Each refreshes state and grasp geometry. The first open-jaw hover uses 15 steps and misses position by 0.012903782642266512 while reaching requested yaw. The second uses one additional step and reaches both position and yaw at step 16. The twelve attenuation-window commands are exposed and changed.

The second response contains two byte-identical pickup blocks matching cells 003 and 004. They reuse persistent grasp point g and lift height high. In the first block, descent reaches at step 22, closure ends at step 26 without sampled holding, and the closed lift reaches at step 34 with holding true. The repeated open-jaw descent ends at step 41 with holding false and position not reached (final_dist=0.0013119979685341503). Thus an established sampled grasp is lost during the repeated open-jaw approach.

The repeated closure ends at step 45 unheld. The final closed lift executes the remaining five steps and ends at step 50 holding true, position not reached (final_dist=0.04944414559016628), truncated and native false, with goal_dist=0.46657. No goal-transport or placement action executes. The finish acknowledges horizon exhaustion and repetition; that explanation is checked against the received code and physical endpoints rather than accepted by itself.

Direct tools, ReAct and CaP succeed on this same initial scene. The review identifies received repetition and the observed grasp-loss sequence, but cannot determine its model-versus-proxy origin or prove that removing repetition would have completed the task. No deduplicated executor, alternative transport, horizon extension or replacement attempt was run.

The validated JSON binds each observation to archived source hashes and explicit evidence locators. Annotation provenance does not establish a counterfactual causal effect; no policy revision or replacement trial is part of this review.
