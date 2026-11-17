# Batch 075: complete trace-linked failure review

This attenuation batch contains 30 attempts: **29 native successes and one unsuccessful physical execution**. No host/provider interruption or unknown usage occurs. All attempts retain the registered source-amendment receipts. This is partial B2 coverage, not a complete-panel ranking.

The [validated review JSON](cause-review.json) has SHA256
`ba3cbb01303b7caf3214f506c41e8c9716dd66d20150c26ca856b401487b09cb`. See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

GauzeRetrieve 871008 CaP high returns at the first hover guard at step 12, leaving 38 steps. Its two-attempt loop and later feedback/correction branches exist, but no descent, closure, lift or transport executes. The hover misses its target, and the policy emits Hover unreachable. That text is not an independent feasibility result. The program returns normally, with native success false and no truncation.

Direct tools, ReAct, CodeAct and native online PyRUA succeed on the same initial scene. Their separately generated policies are not counterfactual tests of the guard or motion parameters. No modified policy, extended local motion, horizon extension or replacement was run. Unused steps alone do not prove recoverability.

## B2_GauzeRetrieve_s871008_cap_high_r0

The only physical primitive is the initial open-jaw hover, capped at twelve environment steps. It ends at step 12 with position reached=false and final_dist=0.021583569391481768; no angle target is requested and holding remains false. All twelve attenuation-window commands are exposed and changed.

The generated policy contains a two-attempt pickup loop and later feedback/correction branches, but the first-hover guard at lines 42-45 returns from the policy before descent, closure, lift, transport or release. The additional distance check exceeds 0.15*u, where u=0.01*world_scale. The emitted text Hover unreachable is the policy explanation, not independent evidence of geometric infeasibility.

The single Python policy and finish return normally, with no execution error. Native success is false, 38 steps remain and no truncation occurs. One policy-generation request reports 11,561 tokens with complete usage; no helper-generation or outer-repair request and no provider interruption occurs. Available feedback loops and local retries are not removed, but their later branches are not reached in this trajectory.

Direct tools, ReAct, CodeAct and native online PyRUA succeed on the same initial scene under the registered intervention. These are separately generated policies, not counterfactual tests of the hover guard or local motion parameters. This is an incomplete normal return at the initial approach guard. No changed policy, extended local motion, horizon extension or replacement was run; unused steps alone do not establish recoverability.
