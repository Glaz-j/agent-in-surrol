# Batch 058: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Both
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`bcd14947fc55053594fabfb1beed1707e57d20a157270c6ed898bc386caa3cc8`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871001, CaP high | 22 | 28 | Incomplete normal return |
| PegTransfer 871009, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

CaP reaches the sampled tool targets but does not establish receiver holding
after donor release and local recovery. It returns through an explicit holding
check before delivery. Geometric motion completion and remaining steps do not
establish native success or successful alternative recovery.

CodeAct receives two AST-equivalent, byte-different pickup blocks. It establishes
holding, loses it during repeated open-jaw descent, then reestablishes holding
and reaches the final lift target exactly at the horizon. No goal-transfer
command executes. The initial repeated hover costs zero extra physical steps.
These observations distinguish byte identity from source equivalence, and
holding or reached motion from completed transfer. The received-response
boundary leaves model versus proxy origin unresolved.

## B1_NeedleRegrasp_s871001_cap_high_r0

Paired positioning reaches both tool targets at step 6 while the donor holds. Receiver hover and descent reach at steps 12 and 13. Receiver closure through step 17 leaves donor-only holding; donor release through step 18 leaves both arms unheld.

The open-jaw donor retreat reaches at step 21 while both arms remain unheld. A closed-jaw receiver lift reaches at step 22 without establishing holding. The explicit holding check at lines 102-104 returns before delivery at line 106 onward.

Final native success is false with 28 steps remaining and no truncation. This is an incomplete normal return after unsuccessful handoff and local recovery, despite geometric completion of the sampled motion targets. The remaining budget does not establish a successful alternative recovery.

One policy-generation request has 12,569 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. No modified policy or replacement was run.

## B1_PegTransfer_s871009_codeact_high_r0

The first response contains two initialization/hover blocks with AST-equivalent but byte-different code, each refreshing state. The first hover reaches at step 10; the second reaches with zero additional environment steps. The second response likewise contains two AST-equivalent but byte-different pickup blocks, matching cells 003 and 004. These are not byte-identical-block observations.

The first pickup descent reaches at step 17, closure through step 21 is unheld, and the closed-jaw lift reaches at step 30 with holding=true. The repeated open-jaw descent ends at step 38 with reached=false, final_dist=0.016114179052062572, and holding=false. Closure through step 42 remains unheld.

The final closed-jaw lift uses eight more steps and reaches its geometric target at step 50 with holding=true and truncation. Native success remains false and no goal-delivery command executes. Thus holding and a reached lift are restored at the horizon, while the transfer task is incomplete.

All four Python turns and finish return normally. Three online requests have 35,705 reported tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after repeated pickup, loss and reestablishment of holding. The received responses already contain both source blocks; model versus proxy origin is unresolved. No deduplicated policy or replacement was run.
