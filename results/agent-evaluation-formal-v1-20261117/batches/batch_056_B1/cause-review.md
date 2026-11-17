# Batch 056: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Both
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`7e841acad3bcdfb21c5e52cf91fb7a740dffcc1a44b35b02d36bcee8b156f3a1`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871001, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871001, CaP high | 25 | 25 | Incomplete normal return |

The two failures have different observed mechanisms. CodeAct establishes donor
and receiver grasps, then loses the receiver grasp during a repeated open-jaw
handoff already present in a received response. Its repeated additive carry
also computes a new target and consumes four more steps; identical code is
not an identical-coordinate or zero-step execution. Later recovery and unheld
transport exhaust the horizon. Upstream model versus proxy attribution remains
unresolved.

CaP never records holding at the sampled primitive ends. After its initial
pickup fails, it opens and retries the approach; that motion fails positional
and angular criteria, triggering a return before carry or handoff. Neither
remaining steps nor a residual proves successful alternative recovery.

## B1_BiPegTransfer_s871001_codeact_high_r0

Donor (arm 1) lift reaches at step 18 with holding=true. The third completed response contains two byte-identical carry blocks, matching cells 005 and 006. Each reads the current tip position and adds shift_y. The first carry reaches at step 20; the second recomputes a different target, uses four more steps through step 24, reports reached=false with final_dist=0.0011337802007466095, and retains donor holding. This repetition is not a zero-step carry or an identical-coordinate replay.

The fourth completed response contains two byte-identical handoff blocks, matching cells 007 and 008. The first receiver hover and descent reach at steps 26 and 28; receiver closure through step 31 leaves donor-only holding. Donor release through step 33 establishes receiver holding=true, so the handoff does establish a receiver grasp.

The repeated handoff refreshes geometry and commands an open-jaw receiver hover, reaching at step 34 with both arms unheld. Its descent reaches at step 36, closure through step 39 remains unheld, and donor release through step 41 remains unheld. Identical source recomputes coordinates from fresh state.

The recovery approach ends at step 44 with reached=false and final_dist=0.002420119063485758. Closure through step 45 remains unheld; the closed-jaw lift reaches at step 46 while unheld. With four steps left, cell 010 skips its extra recovery guarded by steps_left>5, attempts transport while unheld through step 49 (reached=false, final_dist=0.022304218610328597), then opens for one step. Native success is false at step 50 with truncation.

All ten Python turns and finish return normally. Six online requests have 85,191 reported tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established receiver grasp, recovery and unheld transport. Repeated blocks are already present in received service responses; upstream model generation versus proxy transformation is unresolved. No deduplicated policy or replacement was run.

## B1_BiPegTransfer_s871001_cap_high_r0

Paired initial approaches reach both tool targets at step 5. The donor descent reaches at step 10, closure through step 13 leaves donor holding=false, and the closed-jaw donor lift reaches at step 18 without establishing holding. No sampled primitive-end state in this attempt records either arm holding.

The policy detects the failed initial grasp and takes its local retry branch. Donor opening through step 19 is followed by an open-jaw retry descent using fresh grasp geometry and yaw. That motion ends at step 25 with reached=false, angle_reached=false, final_dist=0.01017688922189498 and angle_error=-0.1092475592318003.

The explicit failed-reach check at lines 94-97 returns before retry closure/lift, transport, handoff and delivery. Final native success is false with 25 steps remaining and no truncation. This is an incomplete normal return after unsuccessful initial pickup and retry approach, distinct from losing an established handoff. The residuals and unused budget do not prove a sole mechanical cause or successful counterfactual recovery.

One policy-generation request has 13,022 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. No modified policy or replacement was run.
