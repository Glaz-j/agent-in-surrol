# Batch 085: complete trace-linked review

This batch contains **30 registered attempts and 29 confirmed benchmark completions**. Infrastructure interruptions: 0; unknown native verdicts: 0. Every unsuccessful or unknown attempt is retained and reviewed below.

The [validated review JSON](cause-review.json) has SHA256 `4c4255837bd4aebe73fb66f968701c766bb4e8122bb2a3048fd5afa2d1f2a622`. See [batch findings](findings.md), [sealed evidence](evidence.tar.gz), and the [scoring contracts](../../../agent-evaluation-score-contract-v1-20261118/README.md). This batch alone does not establish a full-panel ranking.

## B3_PegTransfer_s871000_codeact_high_r1

Environment steps: 50; remaining: 0; native verdict: False.

This is a fresh clean-condition generation, repetition 1, without attenuation or program replay. Three online requests report 35,899 tokens with complete usage and no provider interruption. All four received execute blocks map exactly and in order to four normally returning Python cells; finish also returns normally.

The first response contains two differently formatted approach blocks, not byte-identical blocks. Each refreshes state, grasp point and equivalent-jaw yaw. The first hover reaches position and requested yaw at step 10. The second refreshed hover also returns reached with zero additional physical steps. This pair does not document loss of a grasp, and neither endpoint holds the object.

The second response contains two byte-identical pickup blocks matching cells 003 and 004. Both reuse persistent grasp point g, yaw and lift height high from cell 002. First descent reaches position and yaw at step 19, closure through step 23 has no sampled holding, and the closed lift reaches position at step 32 with holding=true.

The repeated open-jaw descent consumes ten steps and ends at step 42 without holding, position not reached (final_dist=0.0259009105538387) but requested yaw reached. Thus an established sampled grasp is lost during the repeated open-jaw motion. Reclosure through step 46 remains unheld. The final closed lift executes only four remaining steps and ends at step 50 without holding, position not reached (final_dist=0.06966275027535893), truncated and native success=false. No goal transport or placement executes.

Final goal_dist is 0.46008. This is environment-horizon exhaustion after received pickup repetition and an unheld partial final lift. The finish explanation is checked against the response, code and physical endpoints. Received repetition has unresolved model-versus-proxy origin; the trajectory does not establish the outcome of a deduplicated controller or another continuation. No replacement, new recovery policy or horizon extension was run.

The validated JSON binds each observation to archived source hashes and explicit evidence locators. Annotation provenance does not establish a counterfactual causal effect; no policy revision or replacement trial is part of this review.
