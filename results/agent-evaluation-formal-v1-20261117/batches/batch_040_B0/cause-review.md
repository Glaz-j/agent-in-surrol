# Batch 040: trace-linked review of two unsuccessful attempts

The sealed batch contains 30 episodes. PegTransfer seed 871002 and BiPegTransfer
seed 871003 each have 14 successes and one unsuccessful physical execution.
Every unsuccessful attempt has a review. No provider interruption or missing
usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `68d535bd231ebe7646d95e3174dad229a4e70622b6776f111306d43fc3f65589`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Task / configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| PegTransfer / codeact_high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer / cap_high | 21 | 29 | Incomplete normal return |

The PegTransfer attempt receives two identical grasp-and-lift blocks. Repetition
loses an established grasp and exhausts the horizon before delivery, ending
unheld. Upstream model-versus-proxy attribution remains unresolved. The
BiPegTransfer policy retries an unreached donor approach, then returns before
closure. The observations do not establish counterfactual recovery feasibility.
No failed attempt was replaced or rerun.

## B0_BiPegTransfer_s871003_cap_high_r0

The paired approach ends at step 12 with receiver arm 0 reached=true and donor arm 1 reached=false and angle_reached=false. The donor descent then reaches its six-step local limit at step 18 with reached=false, angle_reached=false, final_dist=0.0026736845931933572 and angle_error=-0.18228968391573286.

The policy refreshes the donor grasp point and retries an open-jaw approach without a target angle. It uses three further steps, ending at step 21 with reached=false and final_dist=0.0013158051868664509. Neither arm holds the block.

Lines 93-94 return before donor closure at line 96. No pickup lift, handoff or delivery executes. Native success is false with 29 steps remaining.

Python and finish return normally; the sole generation request has known usage and no provider failure. This is an incomplete normal return after failed approach and local retry, not horizon exhaustion.

The recorded reached guard explains the control-flow exit. The trace does not establish a unique physical cause of approach failure or counterfactual recovery feasibility. No replacement was run.

## B0_PegTransfer_s871002_codeact_high_r0

The initial approach reaches at step 10. Descent reaches at step 19; closure through step 23 leaves holding=false. A closed-jaw lift reaches at step 32 and establishes holding=true.

The second received response contains two identical descent-closure-lift execute blocks; executed cells 003 and 004 are byte-identical. The repeated open-jaw descent reaches its ten-step local limit at step 42 with reached=false, final_dist=0.025917919786800313 and holding=false.

Closure through step 46 does not establish holding. The repeated lift exhausts the 50-step horizon with reached=false, truncated=true and final_dist=0.06964533213940319. The final state remains unheld and native success=false; no delivery command executes.

All four Python turns and finish return normally. Three online requests have known usage and no provider failure. This is unsuccessful horizon exhaustion, not a service interruption.

Repetition is present in the received service payload, but upstream model output and proxy transformations remain indistinguishable from these records. No deduplicated policy, replacement or counterfactual was run.
