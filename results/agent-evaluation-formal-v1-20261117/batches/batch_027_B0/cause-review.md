# Batch 027: trace-linked review of two unsuccessful attempts

The sealed batch contains 30 episodes: all 15 GauzeRetrieve configurations succeed;
BiPegTransfer seed 871004 has 13 successes and two unsuccessful physical executions.
Every unsuccessful attempt has a review. No provider interruption or missing usage
is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `10669a7ce5d14c3a3b7496e31532f77f56621218ae7fc9dc2e84ac1e9c183d9a`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| cap_low | 22 | 28 | Incomplete normal return |
| cap_medium | 19 | 31 | Incomplete normal return |

Both policies return before handoff or delivery, but at different stages: medium
stops after an unsuccessful approach; low stops after closure and lift fail to
establish holding. Remaining steps do not establish that recovery was feasible.
No failed attempt was replaced or rerun.

## B0_BiPegTransfer_s871004_cap_low_r0

The paired approach reports both targets reached at step 10. The open-jaw donor descent reports reached=true at step 14.

Donor closure through step 17 reports grasp_constraint=false and jaws_blocked=true; neither arm holds the object. The subsequent closed-jaw lift reaches its target at step 22, but the donor remains unheld.

Lines 55-56 return after the failed pickup holding check, before carrying, handoff or delivery. Python and finish return normally; the sole generation request completes with known usage and no provider error.

Native success is false with 28 environment steps remaining. The post-closure and post-lift states support an unsuccessful pickup followed by an incomplete normal return. They do not prove a unique physical cause or that unused steps would suffice for recovery. No replacement or counterfactual was run.

## B0_BiPegTransfer_s871004_cap_medium_r0

The paired approach ends at step 12 with arm 0 reached=true and donor arm 1 reached=false and angle_reached=false. The subsequent open-jaw donor descent also reports reached=false and angle_reached=false at its seven-step local limit (step 19), with final_dist=0.0035188292494055325 and angle_error=-0.30633850478177393.

Lines 62-63 return on the unsuccessful descent before donor closure at line 64. The public trace contains no closure, pickup lift, handoff or delivery. Both arms remain unheld.

Python and finish return normally, the sole generation request completes with known usage, and native success is false with 31 environment steps remaining. This is an incomplete normal return, not horizon exhaustion or a service failure.

The observed reached guard explains the early control-flow exit; the trace does not establish a unique physical cause of the failed approach or prove that an alternative policy would recover. No replacement or counterfactual was run.
