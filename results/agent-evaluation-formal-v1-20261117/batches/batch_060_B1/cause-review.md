# Batch 060: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`82d09023f6a612f30c54125816cc52b18a45b0f8e54029dac68d2c078123eabe`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871002, CaP high | 44 | 6 | Incomplete normal return |
| BiPegTransfer 871002, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| PegTransfer 871003, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

CaP completes the BiPegTransfer handoff and retains receiver holding through
transport. Its locally limited transport misses the target; a residual check
returns before releasing, leaving six steps and holding=true. This differs
from the same-scene CodeAct attempt, which loses an established receiver grasp
during a repeated open-jaw handoff and exhausts the horizon after recovery.

The PegTransfer CodeAct attempt similarly establishes holding, then loses it
during repeated pickup and exhausts the horizon while unheld. Repeated blocks
are already present in received responses; upstream model versus proxy origin
remains unresolved. Geometric completion, holding, native success and remaining
steps are reported separately, without a counterfactual recovery claim.

## B1_BiPegTransfer_s871002_cap_high_r0

The initial paired approach ends at step 12 with the receiver target reached but the donor target unreached, including angle_reached=false. Later donor descent reaches at step 14, closure through step 17 remains unheld, and the closed-jaw lift reaches at step 22 with donor holding=true. Thus the initial approach miss does not itself establish failure of all subsequent pickup.

Donor carry reaches at step 29 while holding. Receiver hover and descent reach at steps 33 and 35. Receiver closure through step 38 leaves donor-only holding, but donor release through step 40 establishes receiver (arm 0) holding=true. Donor retreat reaches at step 41 while the receiver continues holding. The handoff succeeds in this sampled execution.

The policy reserves six steps for release and gives transport the remaining three steps. Transport ends at step 44 with receiver still holding, reached=false and final_dist=0.06623494299221085. The explicit delivery-residual check at lines 148-150 returns before opening the receiver. Final native success is false with six steps remaining, holding=true and no truncation, goal_dist=0.15169.

One policy-generation request has 12,659 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after successful handoff and locally bounded transport failure, not loss of an established grasp or horizon exhaustion. Unused release steps do not establish successful alternative completion. No modified policy or replacement was run.

## B1_BiPegTransfer_s871002_codeact_high_r0

Donor lift reaches at step 16 with donor holding=true; carry reaches at step 23. The fourth completed response contains two byte-identical handoff blocks, matching cells 007 and 008. In the first block, receiver descent reaches at step 25, closure through step 28 leaves donor-only holding, donor release through step 30 establishes receiver holding=true, and donor retreat reaches at step 32 while receiver holding remains true.

The repeated handoff refreshes receiver grasp geometry and commands an open-jaw descent. It reaches at step 33 with both arms unheld; closure through step 36 and donor opening through step 38 remain unheld. The repeated donor retreat reaches with zero additional environment steps at step 38. Identical code reads fresh state and can command changed receiver coordinates.

The recovery approach reaches at step 42, closure through step 44 remains unheld, and lift reaches at step 46 while unheld. Cell 010 skips placement because its holding guard is false. The next cell commands two closed-jaw motions while unheld: the first reaches at step 47, the second ends at step 50 with reached=false and final_dist=0.04010621362255092. Final native success is false with truncation, no holding and goal_dist=0.13773.

All eleven Python turns and finish return normally. Seven online requests have 101,542 reported tokens, complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established receiver grasp during repeated handoff and failed recovery, distinct from the same-scene CaP attempt that retains holding and returns before release. Repetition is already in the received response; model versus proxy origin is unresolved. No deduplicated policy or replacement was run.

## B1_PegTransfer_s871003_codeact_high_r0

The first completed response contains two byte-identical state-refresh/hover blocks, matching cells 001 and 002. The first hover reaches at step 10, and the second reaches its refreshed target with zero additional environment steps. Identical code can command refreshed coordinates.

The second completed response contains two byte-identical pickup blocks, matching cells 003 and 004. The first descent reaches at step 19, closure through step 23 remains unheld, and the closed-jaw lift reaches at step 32 with holding=true.

The repeated open-jaw descent ends at step 43 with reached=false, final_dist=0.011094975545373689 and holding=false. Closure through step 47 remains unheld. The final lift uses the last three steps, reports reached=false with final_dist=0.10421842579939278 and ends unheld at step 50 with truncation. Native success is false; no goal-delivery command executes.

All four Python turns and finish return normally. Three online requests have 35,787 reported tokens, complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established grasp during repeated pickup. Repetition is already present in the received responses; model versus proxy origin remains unresolved. No deduplicated policy or replacement was run.
