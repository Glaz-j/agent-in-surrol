# Batch 035: trace-linked review of one unsuccessful attempt

The sealed batch contains 30 episodes. All 15 StaticTrack configurations succeed
on seed 871009; PegTransfer seed 871007 has 14 successes and one unsuccessful
physical execution. Every unsuccessful attempt has a review. No provider
interruption or missing usage is reported in this batch.

The [validated machine-readable review](cause-review.json) binds observations to
archive members, source hashes and JSON pointers or code-line ranges. Its SHA256
is `1c4f78f2bb812065957f788cee9705212dd4e475418ad5f603ed2143745e80fa`.
See [batch findings](findings.md) and the sealed [evidence archive](evidence.tar.gz).

| Configuration | Environment steps | Remaining steps | Observed ending |
|---|---:|---:|---|
| codeact_high, seed 871007 | 50 | 0 | Unsuccessful horizon exhaustion |

The second received response contains two identical execute blocks. The first
establishes holding; the repeated open-jaw descent loses that grasp before a
second lift consumes the horizon. No delivery command executes. Attribution
is limited to the received payload; upstream model output and proxy
transformations cannot be distinguished from these records. No deduplicated
policy, replacement or counterfactual was run.

## B0_PegTransfer_s871007_codeact_high_r0

The initial approach reaches its target at step 7. The first descent reaches at step 16; closure through step 20 leaves holding=false. A closed-jaw lift reaches its target at step 29 and establishes holding=true.

The second received response contains two identical descent-closure-lift execute blocks; executed cells 003 and 004 are byte-identical. The repeated open-jaw descent reaches the old grasp point at step 41 and holding becomes false.

Closure through step 45 does not establish holding. The repeated lift exhausts the environment horizon at step 50: reached=false, truncated=true, and final_dist=0.0754532724530569. Holding is true again, but native task success is false and no delivery command has executed.

All four Python turns and finish return normally. Three online requests have known usage and no provider failure. This is unsuccessful horizon exhaustion, not a service interruption.

Repetition is present in the received service payload. These records do not establish whether the upstream model or proxy transformation produced it. No deduplicated policy, replacement or counterfactual was run.
