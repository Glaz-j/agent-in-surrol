# Batch 038: trace-linked review of two unsuccessful attempts

The sealed batch contains 30 episodes. All 15 ECMReach configurations succeed
on seed 871005; BiPegTransfer seed 871007 has 13 successes and two unsuccessful
physical executions. Every unsuccessful attempt has a review. No provider
interruption or missing usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `e7d6e3da94ff385d89288c21f0b3ca2d6084bccc21062a902323e8bbe1605123`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_low | 16 | 34 | Incomplete normal return |
| cap_medium | 21 | 29 | Incomplete normal return |

Both policies return before donor closure after an unreached open-jaw approach.
Medium additionally refreshes the grasp point and retries; low returns after
its first descent. Neither reaches pickup, handoff or delivery. The reviews
identify observed control-flow exits without asserting a unique physical cause
or counterfactual recovery feasibility. No failed attempt was replaced or rerun.

## B0_BiPegTransfer_s871007_cap_low_r0

The paired approach ends at step 10 with receiver arm 0 reached=true and donor arm 1 reached=false and angle_reached=false.

The subsequent open-jaw donor descent has no target angle and uses its six-step local limit. It ends at step 16 with reached=false and final_dist=0.008780277000856507. Neither arm holds the block.

Lines 55-56 return before donor closure at line 57. No pickup lift, handoff or delivery executes. Native success is false with 34 environment steps remaining.

Python and finish return normally. The sole generation request has known usage and no provider failure. This is an incomplete normal return after failed approach, not horizon exhaustion.

The recorded reached guard explains the early control-flow exit. The trace does not establish a unique physical cause or that unused steps would suffice for recovery. No replacement or counterfactual was run.

## B0_BiPegTransfer_s871007_cap_medium_r0

The paired approach ends at step 12 with receiver arm 0 reached=true and donor arm 1 reached=false and angle_reached=false. The donor descent then uses its six-step local limit, ending at step 18 with reached=false, angle_reached=false, final_dist=0.0022801195695726015 and angle_error=-0.3826499723791592.

The program refreshes the donor grasp point and attempts a further open-jaw approach without a target angle. It uses its three-step local limit, ending at step 21 with reached=false and final_dist=0.013531240747769057. Neither arm holds the block.

Lines 64-65 return before donor closure at line 67. No pickup lift, handoff or delivery executes. Native success is false with 29 environment steps remaining.

Python and finish return normally. The sole generation request completes with known usage and no provider failure. This is an incomplete normal return after failed approach and local retry, not horizon exhaustion.

The recorded reached guard explains the control-flow exit. The trace does not establish a unique physical cause of approach failure or prove that an alternative policy would recover. No replacement or counterfactual was run.
