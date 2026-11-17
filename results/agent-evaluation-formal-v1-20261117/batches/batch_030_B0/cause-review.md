# Batch 030: trace-linked review of one unsuccessful attempt

The sealed batch contains 30 episodes. All 15 NeedlePick configurations succeed
on seed 871000; seed 871008 has 14 successes and one unsuccessful physical execution.
Every unsuccessful attempt has a review. No provider interruption or missing usage
is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `e52b52aeb4685d98bd528c27068be15796f4bbb4f3f8297c763991901a9a4016`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| codeact_high, seed 871008 | 50 | 0 | Unsuccessful horizon exhaustion |

The second received response contains two identical execute blocks. The first
establishes holding; repetition opens the gripper and returns to the old grasp
point before another lift consumes the horizon. Attribution is limited to the
received payload: upstream model output and proxy transformations cannot be
distinguished from these records. No deduplicated policy or replacement was run.

## B0_NeedlePick_s871008_codeact_high_r0

The first approach reaches its target at step 5. Descent reaches at step 14; closure ends at step 18 without a grasp constraint. A closed-jaw lift reaches at step 27 and establishes holding=true.

The second received response contains two identical execute blocks for descent, closure and lift. Executed cells 002 and 003 are byte-identical, consistent with that received payload. The repeated open-jaw descent reaches the original grasp point at step 39 and holding becomes false.

Closure through step 43 does not establish holding. The repeated lift then exhausts the 50-step environment horizon: reached=false, truncated=true, final_dist=0.0359138201873779. Holding is true again at the final state, but native task success is false; no delivery command was executed.

All three Python turns and finish return normally. Three online requests complete with known usage and no provider failure. The final native outcome is unsuccessful horizon exhaustion, not a service interruption.

The logs locate repetition in the received service payload; they do not establish whether the upstream model or proxy transformation produced it. The final model explanation is consistent with repetition but is not used as causal proof. No deduplicated policy, replacement or counterfactual was run.
