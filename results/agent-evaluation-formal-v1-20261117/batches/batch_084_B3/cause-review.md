# Batch 084: complete trace-linked review

This batch contains **30 registered attempts and 26 confirmed benchmark completions**. Infrastructure interruptions: 0; unknown native verdicts: 0. Every unsuccessful or unknown attempt is retained and reviewed below.

The [validated review JSON](cause-review.json) has SHA256 `719a1a77f98f0f9c7f92d62c34018f67b1396178efd6ec280cde68dee67e7cd7`. See [batch findings](findings.md), [sealed evidence](evidence.tar.gz), and the [scoring contracts](../../../agent-evaluation-score-contract-v1-20261118/README.md). This batch alone does not establish a full-panel ranking.

## B3_NeedleRegrasp_s871001_cap_high_r2

Environment steps: 22; remaining: 28; native verdict: False.

This is a fresh clean-condition generation, repetition 2, on the preselected initial scene; no attenuation or replayed program is used. One policy-generation request reports 12,903 tokens with complete usage and no provider interruption. The generated policy has local helper definitions and feedback guards, but no recursive helper-generation request.

The initial paired approach reaches both positions and requested pitches at step 6 with donor arm 0 holding the needle. Receiver hover consumes five steps and ends at step 11 with position not reached (final_dist=0.008739887532780873) but pitch reached. The policy does not branch on that hover result. The subsequent contact descent reaches position at step 12 without a new angle target; angle_reached for that absent target is not an independent pitch correction.

Receiver closure through step 15 leaves only donor holding. Donor opening through step 16 leaves both arms unheld. The paired donor retreat reaches both positions at step 19, still unheld. Receiver reclosure through step 21 and the reached closed-jaw lift at step 22 also remain unheld. No sampled endpoint establishes receiver acquisition after donor release, retreat, reclosure or lift.

The holding guard at lines 111–113 prints Recipient did not establish a grasp and returns before the goal-transport loop. Python and finish both return normally. Native success is false at step 22 with 28 steps left, goal_dist=0.42783 and no truncation. This is an incomplete normal return following failed receiver acquisition, not environment-horizon exhaustion.

The unmodified failed attempt remains in the three-generation scene cluster. Local motion endpoints and model messages do not establish general unreachability or the success of another continuation. No new recovery policy, extended horizon or replacement was run.

## B3_NeedleRegrasp_s871001_cap_high_r1

Environment steps: 11; remaining: 39; native verdict: False.

This is a fresh clean-condition generation, repetition 1, on the preselected initial scene; no attenuation or program replay is used. One policy-generation request reports 12,942 tokens with complete usage and no provider interruption. Local helpers and a nominal two-attempt approach loop exist in the policy, with no recursive helper-generation request.

The initial paired approach reaches both positions and requested pitches at step 6, retaining donor arm 0 holding and leaving receiver arm 1 unheld. The receiver then refreshes its grasp point and attempts an open-jaw hover with a five-step local limit. At step 11 the hover reaches pitch but not position, final_dist=0.008745803293309038. Donor holding remains true.

The guard at lines 79–81 prints Receiver approach did not converge and returns during the first iteration, before contact descent, receiver closure, donor opening, retreat or goal delivery. No second approach iteration executes. This is an incomplete normal return after a local hover miss, not a failed executed handoff, dropped donor grasp or environment-horizon exhaustion.

Python and finish return normally at step 11 with 39 steps remaining, goal_dist=0.3225, native success false and no truncation. The original attempt remains in the registered three-generation scene cluster. A failed local approach does not prove general unreachability or the success of another continuation. No extended local motion, controller modification, horizon extension or replacement was run.

## B3_BiPegTransfer_s871000_codeact_high_r2

Environment steps: 45; remaining: 5; native verdict: False.

This is a fresh clean-condition generation, repetition 2, without attenuation or program replay. Six online requests report 82,325 tokens with complete usage and no provider interruption. Nine received execute blocks map exactly and in order to nine normally returning Python cells; finish also returns normally.

The second response contains different source-pickup and state-only blocks, not a duplicate physical pickup. Initial paired positioning reaches both positions and requested yaws at step 5. Source arm 1 descent reaches at step 10, closure ends at step 13 without sampled holding, and the closed lift reaches at step 18 with donor holding=true.

The third received response contains byte-identical carry blocks matching cells 004 and 005. The first carry reaches at step 22 retaining donor holding. The repeated carry consumes zero additional environment steps and retains holding; this repetition does not establish damage.

The fourth response contains two byte-identical handoff blocks matching cells 006 and 007. Each refreshes receiver arm 0 state and recomputes its grasp point. In the first block, the open hover already lies within tolerance and consumes zero steps, descent reaches at step 24, closure through step 27 leaves only donor holding, and donor opening through step 29 establishes receiver holding=true. The first handoff therefore succeeds at a sampled endpoint.

The repeated block refreshes geometry and commands an open receiver hover. It reaches at step 30 with both arms now unheld, documenting loss of the established receiver grasp during this repeated open-jaw approach. The recomputed receiver descent reaches at step 32, closure through step 35 and repeated donor opening through step 37 remain unheld. Source identity alone does not imply identical targets: live-state recomputation changes the grasp-point target between the two handoff blocks.

The fifth response contains different recovery and conditional-delivery blocks. Recovery position reaches at step 41 but requested yaw does not (angle_error=0.06434245368574842). Closure through step 43 remains unheld. The subsequent no-angle-target closed lift reaches position at step 45 and remains unheld. Cell 009 reads state and skips its delivery branch because holding is false, adding no physical steps.

Native success is false at step 45 with five steps remaining, goal_dist=0.27046 and no truncation. This is an incomplete normal return after successful source pickup and receiver handoff, grasp loss during received repeated approach, and unsuccessful local recovery; it is not global-horizon exhaustion. The review checks the finish explanation against physical endpoints. Received repetition has unresolved model-versus-proxy origin, and no deduplication intervention, alternative recovery, horizon extension or replacement was run.

## B3_BiPegTransfer_s871000_codeact_high_r1

Environment steps: 49; remaining: 1; native verdict: False.

This is a fresh clean-condition generation, repetition 1, without attenuation or program replay. Six online requests report 84,426 tokens with complete usage and no provider interruption. Ten received execute blocks map exactly and in order to ten normally returning Python cells; finish also returns normally.

The first response contains two byte-identical state-only blocks, not repeated physical actions. The second response contains different pickup and lift blocks. Initial paired positioning reaches both positions and requested yaws at step 5. Source arm 1 descent reaches at step 10; closure through step 13 has no sampled holding, followed by a reached closed lift at step 18 with donor holding=true. The third response contains a carry block and a different state-only block; carry reaches at step 22 retaining donor holding.

The fourth response contains two byte-identical handoff blocks, matching cells 007 and 008. Both refresh the receiver arm 0 grasp point. First receiver descent reaches at step 24, closure through step 27 leaves only donor holding, and donor opening through step 29 establishes receiver holding=true. The first handoff therefore succeeds at a sampled endpoint.

The repeated handoff commands an open-jaw receiver descent directly to a refreshed grasp point, without a separate hover. It reaches at step 30 with both arms now unheld, documenting loss of the established receiver grasp during this repeated open-jaw motion. Reclosure through step 33 and repeated donor opening through step 35 remain unheld. The first and repeated descent targets differ because the byte-identical source refreshes live geometry.

The fifth response contains two byte-identical recovery-approach blocks, matching cells 009 and 010. Each refreshes state, grasp point and object yaw. The first seven-step recovery ends at step 42 with position and requested yaw not reached, final_dist=0.09843822819814467 and angle_error=0.27206756384516595. The repeated seven-step approach ends at step 49 with both still not reached, final_dist=0.09820643767828953 and angle_error=0.2768837887886555. No recovery closure, lift or goal transport follows.

Native success is false at step 49 with one step remaining, goal_dist=0.36341, both arms unheld and no truncation. This is an incomplete normal return after established source and receiver grasps, loss during repeated open-jaw handoff, and two failed recovery approaches; it is not horizon exhaustion. The finish asserts that the object lies outside reachable workspace. Observed local misses do not by themselves establish general unreachability or a counterfactual successful continuation. Received repetition has unresolved model-versus-proxy origin; no deduplicated executor, modified recovery, horizon extension or replacement was run.

The validated JSON binds each observation to archived source hashes and explicit evidence locators. Annotation provenance does not establish a counterfactual causal effect; no policy revision or replacement trial is part of this review.
