# Batch 054: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`f13845e97e29e197a0b425f56ae3c7f34445c1c6f350e2f90cf7764e740fc54e`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871005, CodeAct high | 45 | 5 | Incomplete normal return |
| NeedleRegrasp 871005, CaP high | 10 | 40 | Incomplete normal return |
| NeedleRegrasp 871009, CaP high | 31 | 19 | Incomplete normal return |

CodeAct establishes a receiver grasp after donor release, then loses it during
a repeated open-jaw handoff block already present in the received response.
Its repeated carry consumes no extra environment steps; the handoff repeat
re-reads state and commands refreshed coordinates. The later recovery motions
reach while the object remains unheld. Received-response evidence does not
separate upstream model generation from proxy transformation.

The two CaP failures differ. On seed 871005 a four-step hover misses its target
and triggers a return before receiver closure or donor release; the donor
retains the needle. On seed 871009 the initial approaches reach, donor release
leaves both arms unheld, and later recovery approaches fail before closure.
Local reached=false, a policy's unreachable label, and unused global steps are
kept distinct from a proof that every alternative recovery is infeasible.

## B1_BiPegTransfer_s871005_codeact_high_r0

The donor lift reaches at step 17 with donor (arm 1) holding=true. The carry reaches at step 21 while holding. The third completed response contains two byte-identical carry blocks; the second reaches the same target with zero additional environment steps. The first response also repeats a state-only block, without advancing the environment.

The fourth completed response contains two byte-identical handoff blocks, matching cells 006 and 007. The first receiver hover and descent reach at steps 22 and 24; closure through step 27 leaves donor-only holding, but donor release through step 29 establishes receiver (arm 0) holding=true. Thus this handoff does establish a receiver grasp.

The repeated block re-reads state and commands an open-jaw receiver hover. It reaches at step 30 with both arms unheld. Its refreshed descent reaches at step 32, closure through step 35 remains unheld, and donor release through step 37 remains unheld. Identical code recomputes its target from refreshed geometry, so the two handoff blocks do not command identical coordinates.

The later receiver recovery approach reaches at step 41, closure through step 43 remains unheld, and the closed-jaw lift reaches at step 45 while unheld. The agent finishes with native success=false, five steps remaining and no truncation. No delivery move is executed. This is an incomplete normal return after loss of an established receiver grasp and unsuccessful recovery, not horizon exhaustion.

All eight Python turns and finish return normally. Six online requests have 82,877 reported tokens with complete usage and no provider failure. The repeated handoff is already in the received response; these logs do not distinguish upstream model generation from proxy transformation. No deduplicated program or replacement was run.

## B1_NeedleRegrasp_s871005_cap_high_r0

Paired handoff positioning reaches both tool targets at step 6 while the donor holds and the receiver is unheld. The receiver then reads refreshed grasp geometry and commands an open-jaw hover with a local four-step limit.

The hover ends at step 10 with reached=false and final_dist=0.03602158115746196, although angle_reached=true. The explicit check at lines 63-65 reports receiver hover unreachable and returns. No receiver descent, receiver closure, donor release or delivery is executed; the donor still holds at the final state.

Final native success is false with 40 steps remaining and no truncation. This is an incomplete normal return after a locally bounded approach misses its target, distinct from an attempted handoff that leaves both arms unheld. The policy label unreachable and unused steps do not establish global infeasibility or successful alternative recovery.

One policy-generation request has 12,399 reported tokens, complete usage and no provider failure. There is no helper-generation or outer repair request; the single Python turn and finish return normally. No modified policy or replacement was run.

## B1_NeedleRegrasp_s871009_cap_high_r0

Paired centering reaches both targets at step 6 while donor holding=true. Receiver hover and descent reach at steps 11 and 12. Receiver closure through step 16 leaves donor-only holding. Donor release through step 17 leaves both arms unheld.

The paired retreat/receiver-hold motion ends at step 23 with both arms unheld. Donor retreat reports reached=false and final_dist=0.015849898910555174, while the receiver target reports reached=true. The policy then enters a local recovery branch rather than immediately returning.

The open-jaw recovery hover ends at step 27 with reached=false and final_dist=0.14762789574432172. Its following descent ends at step 31 with reached=false and final_dist=0.141899546051026. The explicit check at lines 125-127 returns before recovery closure/lift and before the delivery path. Final native success is false with 19 steps remaining and no truncation.

One policy-generation request has 12,830 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after unsuccessful handoff and recovery approaches, not a pre-handoff hover exit or horizon exhaustion. Recorded residuals do not isolate a sole physical cause or prove all possible recoveries infeasible. No modified policy or replacement was run.
