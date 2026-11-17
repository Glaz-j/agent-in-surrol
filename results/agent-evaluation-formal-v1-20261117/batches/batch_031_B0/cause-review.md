# Batch 031: trace-linked review of three unsuccessful attempts

The sealed batch contains 30 episodes. All 15 GauzeRetrieve configurations succeed
on seed 871009; NeedleRegrasp seed 871004 has 12 successes and three unsuccessful
physical executions. Every unsuccessful attempt has a review. No provider
interruption or missing usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `f7c3e7ab4b6c0cf63980bd69c41a184f1baed3234b6a0104983120a6c6ac06a6`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_low | 23 | 27 | Incomplete normal return |
| cap_medium | 22 | 28 | Incomplete normal return |
| cap_high | 22 | 28 | Incomplete normal return |

Each generated policy reaches the receiving approach, but after donor release
neither arm holds the needle. Donor retreat stops short of its target; a small
receiver lift reaches its target without establishing holding, followed by a
return before delivery. Action parameters, step counts and code guards remain
separately documented. Post-release states support these descriptions; pre-release
holding alone is not treated as decisive. Remaining steps do not establish
recovery feasibility. No failed attempt was replaced or rerun.

## B0_NeedleRegrasp_s871004_cap_high_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 14 with donor holding=true and receiver holding=false.

Donor release at step 16 leaves neither arm holding. In the paired donor retreat and stationary closed receiver, the donor reaches its five-step local limit with reached=false and final_dist=0.0023698989108383917 at step 21; the receiver target is reached. Neither arm holds the needle.

The policy tries a small closed-jaw receiver lift. It reaches its target at step 22 but holding remains false. Lines 122-124 return before the delivery loop.

Native success is false with 28 environment steps remaining. Python and finish return normally; the sole generation request completes with known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.

Post-release, post-retreat and post-lift states support the unsuccessful transfer and local recovery description; pre-release holding alone is not treated as decisive. No unique physical cause or alternative recovery feasibility is inferred. No replacement or counterfactual was run.

## B0_NeedleRegrasp_s871004_cap_low_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 15 with only donor holding. Donor release at step 17 leaves neither arm holding.

Donor retreat reaches its five-step local limit at step 22 with reached=false and final_dist=0.002359898910626756. Neither arm holds the needle.

A small closed-jaw receiver lift reaches its target at step 23 but receiver holding remains false. Lines 80-81 return before delivery at line 91.

Native success is false with 27 environment steps remaining. Python and finish return normally; the sole generation request completes with known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.

Post-release and subsequent states support the description, rather than pre-release holding alone. No unique physical cause or counterfactual recovery feasibility is established; no replacement was run.

## B0_NeedleRegrasp_s871004_cap_medium_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure through step 15 leaves only donor holding. Donor release at step 16 leaves neither arm holding.

The donor retreat reaches its five-step local limit at step 21 with reached=false and final_dist=0.002359898910681961. Receiver holding remains false.

The program attempts a small closed-jaw receiver lift, which reaches its target at step 22 without establishing holding. Lines 77-79 return before delivery at line 88.

Native success is false with 28 environment steps remaining. Python and finish return normally; the sole generation request has known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.

The description uses post-release and subsequent states; pre-release holding alone is not treated as decisive. No unique physical cause or counterfactual recovery feasibility is established, and no replacement was run.
