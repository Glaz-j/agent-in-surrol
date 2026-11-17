# Batch 071: complete trace-linked failure review

This B2 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs. Both unsuccessful
PegTransfer attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`f1e16c067bf8959387f82f6750e143c1d0074b4c1a5a9274cf162f2b4abb878c`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). Earlier attempts are
retained without replacement. This is partial attenuation-panel coverage.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| PegTransfer 871006, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| PegTransfer 871006, CaP high | 12 | 38 | Incomplete normal return |

CodeAct establishes a grasp on its first lift, loses it during a received
byte-identical repeated open-jaw pickup sequence, and reestablishes holding
during the final truncated lift. It never transfers to the target. CaP exits
through its initial hover guard at step 12, before any grasp attempt, despite
having a later pickup retry loop. These distinct paths must not be merged into
a single generic recovery explanation.

Same-scene direct tools, ReAct and PyRUA succeed. These sampled-policy controls
do not isolate the causal effect of local limits, attenuation or service output.
The repeated CodeAct pickup is verified in received responses and executed cells;
its model-versus-proxy origin remains unresolved. No modified controller,
deduplicated execution, horizon extension or replacement was run.

## B2_PegTransfer_s871006_codeact_high_r0

The first response contains two syntactically different initialization/hover blocks, matching cells 001 and 002. The first hover reaches at step 13; the second refreshes state and stored targets and reaches within tolerance with zero additional steps. These initial blocks are not described as byte-identical. Twelve attenuation-window commands are exposed and changed.

The second response contains two byte-identical descent/closure/lift blocks matching cells 003 and 004. The first descent reaches at step 18, closure through step 22 remains unheld, and closed-jaw lift reaches at step 31 with holding=true.

The repeated block descends to the stored original grasp target with an open gripper, reaching at step 39 while holding becomes false. Repeated closure through step 43 remains unheld. The repeated closed-jaw lift exhausts the horizon at step 50 with reached=false and final_dist=0.03594416473828419, but holding=true is reestablished at that sampled endpoint. No goal-delivery or release command executes. Native success is false with truncation.

All four Python turns and finish return normally. Three online requests report 35,793 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after initial acquisition, received repeated pickup with temporary grasp loss, and regrasp before any transfer. Repetition is present in the received payload; model-versus-proxy origin is unresolved. No deduplicated controller, extended horizon or replacement was run.

## B2_PegTransfer_s871006_cap_high_r0

The only physical primitive is the initial open-jaw hover, using a 12-step local limit. It ends at environment step 12 with reached=false and final_dist=0.009411183046939539, while the requested angle is reached and holding=false. All twelve attenuation-window commands are exposed and changed.

The policy contains a two-attempt pickup loop, but the first hover guard at lines 45-47 returns from the policy rather than proceeding to descent or another iteration. No closure, lift, transport or release executes. The policy output reports Hover did not converge and no execution error.

The single Python policy turn and finish return normally. Native success is false with 38 steps remaining and no truncation. One policy-generation request reports 11,515 tokens with complete usage, no helper-generation/outer-repair request and no provider failure. This is an incomplete normal return at the initial hover guard, distinct from the paired CodeAct attempt that grasps twice but exhausts the horizon before transfer. No modified policy, longer local motion or replacement was run; unused steps do not prove successful recoverability.
