# Batch 032: trace-linked review of four unsuccessful attempts

The sealed batch contains 30 episodes. All 15 PegTransfer configurations succeed
on seed 871005; NeedleRegrasp seed 871000 has 11 successes and four unsuccessful
physical executions. Every unsuccessful attempt has a review. No provider
interruption or missing usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `4bcf8df5c237d19f3973f016fbb4582e136617d974589cef508c7f194888b290`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_low | 34 | 16 | Incomplete normal return |
| cap_medium | 19 | 31 | Incomplete normal return |
| cap_high | 21 | 29 | Incomplete normal return |
| codeact_medium | 39 | 11 | Incomplete normal return |

The CaP variants differ after release: low attempts unheld delivery; medium and
high attempt a local lift. CodeAct-medium has an unreached receiver approach,
continues with closure and release, then attempts fresh online recovery. All four
end without native success. Post-release and subsequent states support the
observations; pre-release holding alone is not treated as decisive. The final
CodeAct recovery-infeasibility statement is an agent assessment, not a verified
geometric impossibility. No counterfactual or replacement was run.

## B0_NeedleRegrasp_s871000_cap_high_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 15 with only donor holding. Donor release at step 16 leaves neither arm holding.

The paired donor retreat and stationary closed receiver reach their targets at step 19 without establishing receiver holding. A subsequent closed-jaw receiver lift reaches its target at step 21 but holding remains false.

Lines 114-116 return before the delivery loop. Native success is false with 29 environment steps remaining. Python and finish return normally; the sole generation request has known usage and no provider failure.

This is an incomplete normal return after unsuccessful transfer and local lift recovery. Post-release and subsequent states support the description; pre-release holding alone is not used as proof. No counterfactual or replacement was run, and unused steps do not establish recovery feasibility.

## B0_NeedleRegrasp_s871000_cap_low_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 15 with only donor holding. Donor release at step 17 leaves neither arm holding.

Donor retreat reaches its target at step 20 but receiver holding remains false. The code then commands tracked-point-error delivery without a prior holding guard.

The delivery movement uses its 14-step local limit, ending at step 34 with reached=false and final_dist=0.10130029182435621; both arms remain unheld. The loop breaks at lines 88-89 because receiver holding is false before and after the move.

Native success is false with 16 steps remaining. Python and finish return normally; the sole generation request has known usage and no provider failure. This is an incomplete normal return, not horizon exhaustion.

Post-release and subsequent states support unsuccessful transfer and unheld delivery, rather than pre-release holding alone. No replacement or counterfactual was run; unused steps do not establish recovery feasibility.

## B0_NeedleRegrasp_s871000_cap_medium_r0

The paired approach, receiver hover and descent report reached=true at steps 6, 10 and 11. Receiver closure ends at step 15 with only donor holding. Donor release at step 16 leaves neither arm holding.

The donor retreat reaches its target at step 18 but receiver holding remains false. A small closed-jaw receiver lift reaches its target at step 19 without establishing holding.

Lines 84-85 return before delivery at line 95. Native success is false with 31 environment steps remaining. Python and finish return normally; one generation request completes with known usage and no provider failure.

This is an incomplete normal return after unsuccessful transfer and local lift recovery. Post-release and subsequent states support the description rather than pre-release holding alone. No replacement or counterfactual was run, and unused steps do not prove recovery feasibility.

## B0_NeedleRegrasp_s871000_codeact_medium_r0

The paired approach ends at step 14 with donor reached=true and receiver reached=false. A further open-jaw receiver approach ends at its four-step limit at step 18 with reached=false and final_dist=0.00125966827137708.

Receiver closure through step 22 leaves only donor holding. Donor release at step 23 leaves neither arm holding. Donor retreat reaches its target at step 27 without establishing receiver holding.

Fresh online code attempts an open-jaw recovery approach based on achieved_goal. It stops at step 36 with reached=false and final_dist=0.14525105414470854, then closes the receiver through step 39 without establishing holding.

The final received response ends the attempt and describes recovery as infeasible. That is the agent assessment, not a verified geometric impossibility or counterfactual result. Native success is false with 11 steps remaining.

All six Python turns and finish return normally. Five online requests complete with known usage and no provider failure. This is an incomplete normal return after unsuccessful handoff and recovery, not horizon exhaustion. Post-release and subsequent states support the description; no replacement or counterfactual was run.
