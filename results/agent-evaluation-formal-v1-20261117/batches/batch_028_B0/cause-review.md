# Batch 028: trace-linked review of three unsuccessful attempts

The sealed batch contains 30 episodes: all 15 GauzeRetrieve configurations succeed;
NeedleRegrasp seed 871007 has 12 successes and three unsuccessful physical executions.
Every unsuccessful attempt has a review. No provider interruption or missing usage
is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `95a6b13ca969a989b8bd2ff69a9e70955177deb7d4500dd0ed016380f6d459f8`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_low | 21 | 29 | Incomplete normal return |
| cap_medium | 34 | 16 | Incomplete normal return |
| cap_high | 26 | 24 | Incomplete normal return |

The policies differ after the unsuccessful handoff. Low tries a closed-jaw lift;
high also attempts a new approach and closure; medium commands delivery before
checking holding in its correction loop. All three end with native success=false.
Descriptions use post-release and subsequent states, not pre-release holding alone.
Remaining steps do not establish recovery feasibility. No attempt was replaced or rerun.

## B0_NeedleRegrasp_s871007_cap_high_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 15 with only the donor holding.

Donor release at step 17 leaves neither arm holding. The paired donor retreat and stationary closed receiver reach their targets at step 20 without establishing receiver holding.

The program attempts recovery using a refreshed receiver grasp point, with a closed-jaw approach limited to three steps. It ends at step 23 with reached=false and final_dist=0.22443875564971918. An additional closure through step 25 and a successful lift to step 26 both leave the receiver unheld.

Lines 123-125 return before the delivery loop. Native success is false with 24 environment steps remaining. Python and finish return normally; the sole generation request completes with known usage and no provider error.

This is an incomplete normal return after failed transfer and local recovery, not horizon exhaustion. Post-release and subsequent states support the description; pre-release holding alone is not used as proof. No counterfactual or replacement was run, and remaining steps do not establish recovery feasibility.

## B0_NeedleRegrasp_s871007_cap_low_r0

The paired approach, receiver hover and descent all report reached=true, ending at steps 6, 10 and 11. Receiver closure ends at step 15 with donor holding=true and receiver holding=false.

After donor opening at step 17, neither arm holds the needle. The donor retreats along negative x and reaches its target at step 20; receiver holding remains false.

The program checks receiver holding and attempts a closed-jaw lift. That lift reaches its target at step 21 without establishing holding. Lines 77-78 return before delivery at line 83 or the subsequent correction loop.

Python and finish return normally. One generation request completes with known usage and no provider error. Native success is false with 29 environment steps remaining: this is an incomplete normal return, not horizon exhaustion.

Pre-release receiver holding=false alone is not used as proof of failed transfer. Post-release, post-retreat and post-lift states support the description. Remaining steps do not establish that recovery was feasible; no replacement or counterfactual was run.

## B0_NeedleRegrasp_s871007_cap_medium_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure at step 15 leaves only donor holding. Donor release at step 16 leaves neither arm holding.

The paired donor retreat and stationary closed receiver reach their targets at step 19, but receiver holding remains false.

The code prints receiver holding and then commands delivery without a holding guard. This movement consumes its 15-step local limit, ending at step 34 with reached=false and final_dist=0.06338029182439794. Neither arm holds the needle.

The subsequent correction loop checks holding and breaks at lines 93-94. The function ends normally with native success=false and 16 environment steps remaining. Python and finish return normally; the sole request has known usage and no provider failure.

This is an incomplete normal return after a failed transfer and unheld delivery attempt, not horizon exhaustion. The description relies on post-release and subsequent states; it does not infer failure solely from pre-release holding. No replacement or counterfactual was run; unused steps do not prove recovery feasibility.
