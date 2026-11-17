# Batch 059: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`dd0308aad5794ea635ce6903f6f2271e6ff9bae74d5fb67b0f492e70d8033925`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871008, CodeAct high | 34 | 16 | Incomplete normal return |
| NeedleRegrasp 871008, CaP high | 22 | 28 | Incomplete normal return |
| PegTransfer 871004, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

On the same NeedleRegrasp initial state, CodeAct establishes receiver holding,
then loses it during a repeated open-jaw handoff and returns after unsuccessful
recovery. CaP never establishes receiver holding after donor release; its
paired donor retreat misses the donor target, and its recovery lift reaches
while unheld. The different sampled paths are kept distinct from a proven
causal effect of individual control parameters.

The PegTransfer CodeAct attempt establishes holding, loses it during repeated
pickup, and exhausts the horizon while unheld. Its initial repeated hover uses
zero extra environment steps. Both CodeAct repetitions are already present
in received service responses; their upstream model versus proxy origin is
unresolved. Agent reachability claims and unused global steps are not treated
as proofs of impossibility or successful alternative recovery.

## B1_NeedleRegrasp_s871008_codeact_high_r0

Paired positioning reaches both targets at step 9 while the donor holds. In the first handoff block, receiver descent reaches at step 10, closure through step 14 leaves donor-only holding, and donor release through step 16 establishes receiver holding=true. Thus a receiver grasp is established.

The third completed response contains two byte-identical handoff blocks, matching cells 005 and 006. The repeated block refreshes receiver grasp geometry and commands an open-jaw descent. It reaches at step 17 with both arms unheld; receiver closure through step 21 and donor opening through step 23 remain unheld. Identical source therefore commands refreshed coordinates.

The later paired open-jaw donor-retreat/receiver-recovery motion ends at step 31 with both targets unreached (final_dist=0.004279898959678979 for donor and 0.14190954605104866 for receiver) and neither arm holding. Receiver closure through step 34 remains unheld. No goal-delivery command executes; the agent finishes with native success=false, 16 steps remaining and no truncation.

All seven Python turns and finish return normally. Five online requests have 66,322 reported tokens with complete usage and no provider failure. This is an incomplete normal return after loss of an established receiver grasp during repeated handoff and unsuccessful recovery, not horizon exhaustion. The final agent explanation attributes recovery failure to workspace reachability; the sampled failed motion does not prove global infeasibility of all alternative recoveries.

Repetition is already present in the received service response. Available records do not distinguish upstream model generation from proxy transformation. No deduplicated policy or replacement was run.

## B1_NeedleRegrasp_s871008_cap_high_r0

Paired centering reaches both targets at step 6 while donor holding=true. Receiver hover and descent reach at steps 11 and 12. Receiver closure through step 16 leaves donor-only holding.

The policy opens the donor during paired retreat with the receiver closed and stationary. At step 21 both arms are unheld. The donor target reports reached=false with final_dist=0.026689898910532243, whereas the receiver target reports reached=true. A closed-jaw receiver lift reaches at step 22 without establishing holding.

The receiver-holding check at lines 105-107 returns before delivery at line 109 onward. Final native success is false with 28 steps remaining and no truncation. This is an incomplete normal return after unsuccessful handoff and local recovery, distinct from the same-scene CodeAct attempt that establishes and then loses receiver holding. The donor residual does not isolate a sole physical cause, and unused steps do not prove alternative recovery would succeed.

One policy-generation request has 12,667 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. No modified policy or replacement was run.

## B1_PegTransfer_s871004_codeact_high_r0

The first completed response contains two byte-identical initialization/hover blocks, matching cells 001 and 002. Each reads fresh state and recomputes geometry; the first hover reaches at step 10, and the second reaches its refreshed target with zero additional environment steps. Identical code does not necessarily command identical coordinates.

The second response contains two byte-identical pickup blocks, matching cells 003 and 004. The first descent reaches at step 19, closure through step 23 is unheld, and the closed-jaw lift reaches at step 32 with holding=true.

The repeated open-jaw descent ends at step 43 with reached=false, final_dist=0.011287569709231034 and holding=false. Closure through step 47 remains unheld. Its final lift uses the last three steps, reports reached=false with final_dist=0.10409754606224281, and ends unheld and truncated at step 50. Native success is false; no goal-delivery command executes.

All four Python turns and finish return normally. Three online requests have 35,846 reported tokens, complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established grasp during repeated pickup. The received responses already contain both code blocks; upstream model versus proxy origin remains unresolved. No deduplicated policy or replacement was run.
