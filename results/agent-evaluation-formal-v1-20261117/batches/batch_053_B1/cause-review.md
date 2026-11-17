# Batch 053: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Both
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`043d9712cb2f6dd6289dc057ff64753bd62d6557ca4eec368f21fb6914b7180d`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior outcome is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871002, CaP high | 21 | 29 | Incomplete normal return |
| NeedleRegrasp 871002, PyRUA high | 41 | 9 | Incomplete normal return |

The failures have distinct observed paths. CaP reaches the handoff and local
recovery targets but never establishes receiver holding, then returns through
an explicit holding check. PyRUA repeatedly misses receiver approach targets,
opens the donor, attempts further recovery while unheld, and explicitly
finishes with failure. Neither attempt exhausts the environment horizon.

Same-scene direct tools, ReAct and CodeAct succeed in the audited batch. These
controls establish success by those sampled policies, not the causal effect of
any individual approach parameter. The PyRUA agent's assertion of impossible
recovery is distinguished from the recorded unsuccessful recovery motions;
no global feasibility proof or alternative-policy rerun was performed.

## B1_NeedleRegrasp_s871002_cap_high_r0

Paired centering reaches both tool targets at step 6 while the donor holds. Receiver hover and descent reach at steps 10 and 11. Receiver closure through step 15 leaves donor holding=true and receiver holding=false.

The policy opens the donor during paired retreat with the receiver closed and stationary. Both motion targets report reached=true at step 18, but both arms are unheld. Additional receiver closure through step 20 remains unheld; a closed-jaw receiver lift reaches at step 21 without establishing holding.

The explicit receiver-holding check at lines 112-114 returns before the delivery path at line 116 onward. Final native success is false with 29 steps remaining and no truncation. Geometric motion completion does not establish a successful handoff, and unused steps do not prove that further recovery would succeed.

One policy-generation request has 12,659 reported tokens with complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after unsuccessful handoff and local recovery, not horizon exhaustion or host startup failure. No modified policy or replacement was run.

## B1_NeedleRegrasp_s871002_pyrua_high_r0

Paired handoff positioning reaches both tool targets at step 9 while donor holding=true and receiver holding=false. Subsequent receiver approaches report reached=false at steps 13, 16, 19 and 25; the step-13 and step-25 motions also report angle_reached=false. Receiver closure through step 22 does not establish holding.

A further receiver approach ends at step 27 with reached=false (final_dist=0.0017950722309386536), followed by closure through step 30 while only the donor holds. The agent then opens the donor for one step; both arms are unheld at step 31. No sampled primitive-end state establishes receiver holding in this attempt.

The paired open-jaw donor-retreat/receiver-recovery motion through step 36 misses both targets (final_dist=0.02593989892582036 and 0.025000763015809665) and remains unheld. A further open-jaw receiver recovery approach ends at step 41 with reached=false, final_dist=0.14191954605345583 and both arms unheld. No delivery command executes.

The agent explicitly finishes with failure after nine normally returned Python turns. Final native success is false with nine environment steps remaining and no truncation. Its final explanation says recovery is impossible from the current pose; the trace verifies unsuccessful sampled recovery motions, not global unreachability or impossibility of every alternative policy.

Ten online requests have 136,873 reported tokens, complete usage and no provider failure. This is an incomplete normal return after unsuccessful handoff approaches, donor release and recovery, not horizon exhaustion or a service interruption. No modified policy or replacement was run.

The [context-normalization review](../../../agent-evaluation-context-normalization-review-v1-20261117/README.md) documents an audit-only quotation fix. The raw evidence archive and all outcomes remain byte-identical.
