# Batch 052: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`1ffc740d94022efa05854f608f236ab7436001fbc13221e8700e7ac829d1214c`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). The original protocol
and all prior outcomes are retained. This is partial B1 coverage, not the full
wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871004, CaP high | 22 | 28 | Incomplete normal return |
| PegTransfer 871001, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

CaP's receiver does not establish holding after donor release, retreat and a
recovery lift. The paired donor retreat misses its geometric target while the
receiver movement reaches. Its holding check returns before delivery. Neither
unused steps nor the donor residual proves a successful alternative recovery.

CodeAct first establishes holding, then loses it during a repeated open-jaw
pickup already present in a received response. Its initial repeated hover
uses zero extra environment steps; the later pickup is the state-changing
repetition. The received-payload boundary does not distinguish upstream model
generation from proxy transformation. No deduplicated program or replacement
was evaluated.

## B1_NeedleRegrasp_s871004_cap_high_r0

Paired centering reaches both tool targets at step 6 while the donor holds. Receiver hover and descent reach at steps 10 and 11. Receiver closure through step 15 leaves receiver holding=false while donor holding=true.

The policy opens the donor during a paired retreat/receiver-hold command. At step 21 both arms are unheld; the donor retreat reports reached=false with final_dist=0.002359898911062565, while the receiver motion reports reached=true. These are distinct motion and grasp outcomes.

A closed-jaw receiver lift reaches at step 22 without establishing holding. The explicit holding check at lines 110-112 returns before the delivery path at line 114 onward. Final native success is false with 28 steps remaining and no truncation. The record does not prove that further recovery would have succeeded or isolate the donor retreat residual as the sole cause.

One policy-generation request has 12,856 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after unsuccessful handoff and recovery, not horizon exhaustion or a host startup error. No modified policy or replacement was run.

## B1_PegTransfer_s871001_codeact_high_r0

The first completed response contains two distinct hover blocks, each reading fresh state. Their hover commands reach at step 10, with the second consuming zero additional environment steps. They are not byte-identical programs; this review does not count the repeated hover as a physical-step cost.

The second completed response contains two byte-identical descend/close/lift blocks, matching workspace cells 003 and 004. The first descent reaches at step 19; closure ends unheld at step 23; the closed-jaw lift reaches at step 32 with holding=true.

The duplicate pickup then commands an open-jaw descent to the stored grasp target. At step 42 this motion reports reached=false and final_dist=0.025906088627407824, and holding is false. Closure through step 46 remains unheld. The final lift uses the last four steps, reports reached=false with final_dist=0.06965701465239074, and ends at step 50 truncated with native success=false. No delivery move is executed.

All four Python turns and finish return normally. There are three online requests with 35,974 reported tokens, complete usage, and no provider failure. This is horizon exhaustion after a held object is lost during the repeated pickup sequence. The source record supports the execution ordering; it does not isolate whether the upstream model or proxy serialization introduced the multiple blocks. No deduplicated-policy rerun or replacement was performed.
