# Batch 082: complete trace-linked review

This batch contains **30 registered attempts and 26 confirmed benchmark completions**. Infrastructure interruptions: 0; unknown native verdicts: 0. Every unsuccessful or unknown attempt is retained and reviewed below.

The [validated review JSON](cause-review.json) has SHA256 `fce3633c98bd65225f4392a7c1d9d64d32c232e62dfa95299478c4e8df1241ff`. See [batch findings](findings.md), [sealed evidence](evidence.tar.gz), and the [scoring contracts](../../../agent-evaluation-score-contract-v1-20261118/README.md). This batch alone does not establish a full-panel ranking.

## B2_GauzeRetrieve_s871003_cap_high_r0

Environment steps: 13; remaining: 37; native verdict: False.

The single policy-generation request reports 11,494 tokens with complete usage and no provider interruption. Python and finish return normally after 13 environment steps, with 37 remaining, native success false and no truncation. Local helpers and feedback guards exist inside the policy; no recursive helper-generation request occurs.

The only physical primitive is the initial open-jaw hover. It uses its 13-step local limit, returns reached=false and final_dist=0.020933247601162202, and leaves the gauze unheld with goal_dist=0.23551. All twelve attenuation-window commands are exposed and changed. No yaw target is requested; an angle_reached value for that absent target is not a separately achieved orientation objective.

The guard at lines 39–41 prints Hover not reached and returns from the policy during the first iteration of its nominal two-attempt loop. Descent, closure, lift, transport and the second iteration never execute. This is an incomplete normal return at a local approach guard, not environment-horizon exhaustion.

All four other methods succeed on the same initial scene. The trajectory does not prove general unreachability or that any particular continuation would succeed. No extended local motion, controller modification, horizon extension or replacement was run.

## B2_NeedleRegrasp_s871008_cap_high_r0

Environment steps: 29; remaining: 21; native verdict: False.

The single policy-generation request reports 12,879 tokens with complete usage and no provider interruption. Python and finish return normally at step 29 with 21 steps remaining, native success false and no truncation. No recursive helper request occurs; the generated policy contains local helpers and feedback checks.

The initial paired approach reaches both positions and requested pitches at step 12, retaining the initial donor grasp. The receiver hover reaches position and pitch at step 17. Contact at step 18 reaches position without requesting a new pitch target. Receiver closure through step 22 leaves only donor holding, and donor opening through step 23 leaves both arms unheld. All twelve attenuation-window commands are exposed and changed.

The subsequent no-angle-target paired donor retreat ends at step 28: donor position misses by 0.006689898911854624 while receiver position reaches, and both arms remain unheld. The closed receiver lift reaches its target at step 29, still unheld. No sampled endpoint establishes receiver holding after donor release or lift. Angle_reached for absent angle targets is not a new verification of the original requested pitch.

The holding guard at lines 118–120 prints Receiving grasp did not activate and returns before the goal-delivery loop. Final goal_dist is 0.36682. This is an incomplete normal return after failed receiver acquisition and a reached but unheld lift, with an additional donor-retreat miss; it is not environment-horizon exhaustion.

Native online PyRUA, ReAct and direct tools succeed on the same initial scene. The review does not infer general unreachability or identify a counterfactual successful continuation. No alternative grasp, extended local motion, additional recovery, horizon extension or replacement was run.

## B2_PegTransfer_s871004_react_high_r0

Environment steps: 38; remaining: 12; native verdict: False.

Ten online requests report 119,554 tokens with complete usage and no provider interruption. Two visible think actions at tool indices 1 and 3 return normally without physical steps. All subsequent tools and finish return normally; native success is false at step 38 with twelve steps remaining and no truncation.

The first open-jaw hover uses 13 steps and misses position by 0.08201818355385491 while reaching its requested yaw of 1.52263. After the second visible planning action, the contact command changes the yaw target to -1.61896. Its ten-step execution ends at step 23 with position not reached (final_dist=0.0015065882654351631) and angle_reached=false (angle_error=-0.2970293539822286). A two-step correction ends at step 25 with both still not reached, final_dist=0.001823262824970725 and angle_error=-0.28769080005705927. These are observed target changes and misses, not proof that yaw alone caused failure.

Closure through step 29 leaves holding=false. The subsequent closed-jaw lift uses nine steps, reaches position at step 38 and remains unheld. It requests no angle target; its angle_reached flag is not a new verification of the earlier missed yaw. Final goal_dist is 0.27614. No regrasp or goal transport follows.

The finish reports being stuck and asserts that twelve remaining steps cannot support a safe regrasp and transfer. The review records the incomplete normal return and observed unheld lift, without adopting that assertion as a counterfactual feasibility result. Twelve attenuation-window commands are exposed and changed. Direct tools, CodeAct and native online PyRUA succeed on this scene; CaP has a separately reviewed approach-guard failure. No alternative controller, recovery, horizon extension or replacement was run.

## B2_PegTransfer_s871004_cap_high_r0

Environment steps: 14; remaining: 36; native verdict: False.

The single policy-generation request reports 11,520 tokens with complete usage and no provider interruption. The generated policy contains local helpers and feedback guards, with no recursive helper-generation request. Python and finish return normally at step 14, with 36 steps remaining, native success false and no truncation.

The only physical primitive is the initial open-jaw hover. It uses its 14-step local limit, reaches the requested yaw but misses position by 0.04230361845955842. The object remains unheld with goal_dist=0.20128. All twelve attenuation-window commands are exposed and changed.

Lines 49–50 return immediately when the hover result is not reached. This exits the first iteration of the nominal two-attempt policy before descent, closure, lift or goal transport; no second attempt executes. This is an incomplete normal return at a local approach guard, not a Python error or environment-horizon exhaustion.

Direct tools, CodeAct and native online PyRUA succeed on the same scene, while ReAct has a separately reviewed failed pickup. This trajectory does not prove the hover is generally unreachable or establish a successful alternative continuation. No extended motion, controller revision, horizon extension or replacement was run.

The validated JSON binds each observation to archived source hashes and explicit evidence locators. Annotation provenance does not establish a counterfactual causal effect; no policy revision or replacement trial is part of this review.
