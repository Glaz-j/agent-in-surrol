# Batch 036: trace-linked review of two unsuccessful attempts

The sealed batch contains 30 episodes. BiPegTransfer seed 871000 and NeedlePick
seed 871009 each have 14 successes and one unsuccessful physical execution.
Every unsuccessful attempt has a review. No provider interruption or missing
usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `62ba69be3be4d6e056539ea8ab8c1c37be96d900a5d03d2514a0342c04d8a762`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Task / configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| BiPegTransfer / direct_medium | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedlePick / codeact_high | 50 | 0 | Unsuccessful horizon exhaustion |

The BiPegTransfer attempt records successful receiver holding after donor
release, then an incomplete transport and unsuccessful final placement. Its
pre-release receiver holding=false does not imply handoff failure. The
NeedlePick attempt receives two identical grasp-and-lift blocks; repetition
loses an established grasp and consumes the horizon before delivery. Upstream
model-versus-proxy attribution remains unresolved. No modified policy,
replacement or counterfactual was run.

## B0_BiPegTransfer_s871000_direct_medium_r0

The paired approach and donor descent reach at steps 5 and 10. After closure and lift, donor holding=true is established at step 18. Carry, receiver hover and descent reach their targets through step 28.

Receiver closure ends at step 31 with donor holding=true and receiver holding=false. Donor release at step 33 establishes receiver holding=true. Paired donor retreat and receiver lift reach their targets at step 36 while receiver holding remains true. This trace records a successful handoff despite pre-release receiver holding=false.

The closed-jaw receiver transport consumes its eight-step local limit and ends at step 44 with reached=false, final_dist=0.00129543175148074 and holding=true. The next action opens the receiver for six steps, exhausting the environment horizon at step 50. Native success is false, neither arm holds, and final goal_dist=0.07627.

The final received finish call reports failure. All 17 tool turns return normally; 17 online requests complete with known usage and no provider failure. This is unsuccessful horizon exhaustion after a recorded handoff and unsuccessful delivery, not a service interruption or an unestablished handoff.

The observations distinguish primitive target residual from native task completion and use post-release state to assess transfer. They do not establish a unique physical cause of final placement error or whether a different step allocation would succeed. No replacement or counterfactual was run.

## B0_NeedlePick_s871009_codeact_high_r0

The first approach reaches at step 6. A further refreshed approach reports reached=true with zero simulator steps; it does not consume the action horizon. Subsequent descent reaches at step 15, closure ends at step 19 unheld, and a closed-jaw lift reaches at step 28 with holding=true.

The second received response contains two identical descent-closure-lift execute blocks. Executed cells 004 and 005 are byte-identical. The repeated open-jaw descent reaches the old grasp point at step 40 and holding becomes false.

Closure through step 44 does not establish holding. The repeated lift exhausts the 50-step horizon: reached=false, truncated=true, final_dist=0.05584225198497297. Holding is true again, but native task success is false and no delivery command executes.

All five Python turns and finish return normally. Three online requests complete with known usage and no provider failure. This is unsuccessful horizon exhaustion, not a service interruption.

Repetition is recorded in the received service payload; upstream model output and proxy transformations remain indistinguishable from these records. No deduplicated policy, replacement or counterfactual was run.
