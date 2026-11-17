# Batch 057: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`a4fcf5ee6dbce663a815a7cca0c1a3342ee556a6ed52223e063fc1518d647022`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871009, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedlePick 871007, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedleRegrasp 871007, CaP high | 22 | 28 | Incomplete normal return |

CodeAct repetition has distinct physical consequences in the two failures.
BiPegTransfer establishes a receiver grasp, loses it during a repeated open-jaw
handoff, then reaches a later transport target while unheld before exhausting
the horizon. NeedlePick repeats pickup after an established grasp; holding is
lost and then reestablished during the final lift, but that lift is truncated
before goal delivery. A final holding flag is not native task completion.
Both repetitions are already present in received responses; the evidence does
not distinguish upstream model generation from proxy transformation.

CaP reaches its approach, retreat and local recovery-lift targets but never
establishes receiver holding after donor release. Its holding check returns
before delivery. Neither remaining steps nor geometric motion completion
establishes successful alternative recovery.

## B1_BiPegTransfer_s871009_codeact_high_r0

Donor lift reaches at step 18 with donor (arm 1) holding=true. The third completed response contains two byte-identical carry blocks, matching cells 006 and 007. The first carry reaches at step 22; the second reaches the same stored target with zero extra environment steps while donor holding remains true.

The fourth completed response contains two byte-identical handoff blocks, matching cells 008 and 009. The first receiver hover and descent reach at steps 23 and 25. Closure through step 28 leaves donor-only holding, but donor release through step 30 establishes receiver (arm 0) holding=true. The handoff therefore does establish a receiver grasp.

The repeated handoff refreshes geometry and commands an open-jaw receiver hover. It reaches at step 31 with both arms unheld. Its descent reaches at step 33; closure through step 36 and donor opening through step 38 remain unheld. Identical source recomputes coordinates from fresh state.

The recovery approach ends at step 41 with reached=false and final_dist=0.002204806281367305, closure through step 42 remains unheld, and lift reaches at step 44 while unheld. Cell 011 performs no new physical action because its recovery condition step==38 and subsequent holding condition are both false. A later unconditional transport in cell 012 reaches its tool target at step 49 while unheld, followed by opening through step 50. Final native success is false, truncated, with goal_dist=0.03936.

All twelve Python turns and finish return normally. Seven online requests have 106,976 reported tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established receiver grasp, recovery and unheld delivery. Repeated blocks are already present in received service responses; the logs do not distinguish upstream model generation from proxy transformation. No deduplicated policy or replacement was run.

## B1_NeedlePick_s871007_codeact_high_r0

The first response contains two distinct initialization blocks. The first hover reaches at step 8. The second refreshes state but its hover is guarded by step==0, so it consumes zero environment steps and executes no repeated hover move.

The second response contains two byte-identical descend/close/lift blocks, matching cells 003 and 004. The first descent reaches at step 17; closure through step 21 is unheld, and the closed-jaw lift reaches at step 30 with holding=true.

The repeated open-jaw descent reaches at step 42 with holding=false, and closure through step 46 remains unheld. Its final closed-jaw lift uses the last four steps, reestablishes holding by step 50, but reports reached=false with final_dist=0.09546909763861877 and truncation. Final native success is false despite holding=true. No goal-delivery command is executed.

All four Python turns and finish return normally. Three online requests have 35,384 reported tokens, complete usage and no provider failure. This is unsuccessful horizon exhaustion after repeated pickup, loss and later reestablishment of holding, not a final unheld state or failed initialization. Repetition is already present in the received response; model versus proxy origin remains unresolved. No deduplicated policy or replacement was run.

## B1_NeedleRegrasp_s871007_cap_high_r0

Paired positioning reaches both targets at step 6 while the donor holds. Receiver hover and descent reach at steps 10 and 11. Receiver closure through step 14 leaves donor-only holding; donor release through step 16 leaves both arms unheld.

The paired donor retreat and receiver hold both reach their tool targets at step 19 while both arms remain unheld. Additional receiver closure through step 21 remains unheld, and a closed-jaw lift reaches at step 22 without establishing holding.

The explicit receiver-holding check at lines 128-130 returns before delivery at line 132 onward. Final native success is false with 28 steps remaining and no truncation. This is an incomplete normal return after unsuccessful handoff and local recovery despite geometric motion completion, not a pre-handoff approach exit or horizon exhaustion. Unused steps do not establish that another recovery would succeed.

One policy-generation request has 12,441 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. No modified policy or replacement was run.
