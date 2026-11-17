# Batch 061: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Both
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`2f6119fd95f1e54bf92b49d56cfa615b28b8c942245c9215fa23296a4d55c2ab`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| PegTransfer 871007, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871003, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

Both attempts lose holding during repeated code already present in received
responses, but their later physical paths differ. PegTransfer reestablishes
holding during the final lift at the horizon, without goal transfer.
BiPegTransfer reestablishes a receiver grasp during recovery, then loses it
again during closed-jaw transport before explicit opening. The later transport
loss is observed without an isolated mechanical cause. The duplicated carry
in that attempt consumes zero extra physical steps before the state-changing
receiver approach.

Normal program return, holding, reached motion and native task completion are
kept separate. The received-payload boundary does not distinguish upstream
model generation from proxy transformation, and no deduplicated policy or
replacement attempt was evaluated.

## B1_PegTransfer_s871007_codeact_high_r0

The initial response has one hover block, and its motion reaches at step 7. The second completed response contains two byte-identical descend/close/lift blocks, matching cells 002 and 003. This attempt has no repeated initialization hover.

The first pickup descent reaches at step 16, closure through step 20 is unheld, and the closed-jaw lift reaches at step 29 with holding=true. The repeated open-jaw descent reaches at step 41 with holding=false; closure through step 45 remains unheld.

The repeated closed-jaw lift uses the last five steps and reestablishes holding by step 50, but reports reached=false with final_dist=0.0754532724530569 and truncation. Final native success is false despite holding=true. No goal-transfer command executes.

All three Python turns and finish return normally. Three online requests have 34,604 reported tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after repeated pickup, loss and reestablishment of holding. Repetition is already present in the received response; the agent admission of accidental duplication does not independently distinguish upstream model generation from proxy transformation. No deduplicated policy or replacement was run.

## B1_BiPegTransfer_s871003_codeact_high_r0

Donor lift reaches at step 20 with donor holding=true. The third completed response contains two byte-identical carry/handoff blocks, matching cells 005 and 006. In the first block, donor carry reaches at step 22, receiver hover and descent reach at steps 23 and 25, closure through step 28 leaves donor-only holding, and donor release through step 30 establishes receiver holding=true.

The repeated carry reaches with zero additional environment steps at step 30 while the receiver holds. The repeated open-jaw receiver hover reaches at step 31 with both arms unheld. A fresh-state receiver descent then ends at step 34 with reached=false and final_dist=0.12637759730083606; closure through step 37 and donor opening through step 39 remain unheld.

The later recovery approach reaches at step 42, closure through step 44 remains unheld, and the closed-jaw lift reaches at step 46 with receiver holding=true. Thus receiver holding is reestablished after the repeated-handoff loss.

The following closed-jaw transport ends at step 48 with reached=false, final_dist=0.0013092148199738507 and holding=false. The object is therefore no longer held before the explicit two-step opening through step 50. Native success is false with truncation and goal_dist=0.04009. The trajectory does not isolate the mechanical cause of loss during this later transport.

All eight Python turns and finish return normally. Five online requests have 70,046 reported tokens, complete usage and no provider failure. This is unsuccessful horizon exhaustion after repeated handoff, recovery with reestablished holding, and later transport loss, not continuously unheld recovery. Repetition is already in the received response; model versus proxy origin is unresolved. No deduplicated policy or replacement was run.
