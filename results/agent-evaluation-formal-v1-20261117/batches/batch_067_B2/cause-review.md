# Batch 067: complete trace-linked failure review

This first B2 batch contains 30 attempts over six registered scenes at requested
high effort: **26 native successes and four unsuccessful physical executions**.
There is no host/provider interruption or unknown usage in this batch. All four
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`ab31b5bee7b47c3073de542e706da50d95fa42e9390d9c71156ac7f0ec0790c9`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No earlier attempt is
replaced. This is partial attenuation-panel coverage, not a full-panel ranking.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| BiPegTransfer 871003, CaP high | 15 | 35 | Incomplete normal return |
| BiPegTransfer 871003, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| GauzeRetrieve 871006, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| BiPegTransfer 871005, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

The CaP failure returns after a locally bounded donor approach/correction at
step 15, before grasping, with 35 steps remaining. The three CodeAct failures
exhaust the horizon after repeated received open-jaw pickup or handoff blocks.
Their trajectories differ: BiPegTransfer 871003 reestablishes a receiver grasp
before unsuccessful final placement; BiPegTransfer 871005 and GauzeRetrieve
871006 do not reestablish holding after their recorded losses.

Attenuation exposure and action transforms are checked by the independent
batch audit. These descriptions do not isolate the causal effect of attenuation,
individual code choices or service transformations. Repetition already exists in
the received payload, but its upstream origin remains unresolved. No deduplicated
execution, modified controller, horizon extension or replacement was run.

## B2_BiPegTransfer_s871003_cap_high_r0

The first paired open-jaw approach uses its 12-step local limit, ending at environment step 12 with both arms unheld. Receiver position is not reached (final_dist=0.0069857066257379) while its angle is reached; donor position and angle are both not reached (final_dist=0.007928894457606198, angle_error=-0.0939951765050342). The result records all 12 intervention-window steps exposed and all 12 applied commands changed under gain 0.5.

The generated policy checks approach.second.reached and permits a three-step donor-hover correction. That correction ends at environment step 15 with reached=false, final_dist=0.001999942488834707, and angle_reached=true. Its explicit guard returns before donor descent, jaw closure, lift, handoff or delivery. Both sampled primitive-end states and the final state are unheld.

The program returns normally at step 15 of 50, leaving 35 steps. Native success is false and neither terminated nor truncated is true. One policy-generation request reports 12,882 tokens with complete usage and no provider failure. This is an incomplete normal return after locally bounded approach and correction, not horizon exhaustion or a service failure. Remaining steps do not prove that an untested continuation would succeed; no replacement or modified policy was run.

## B2_BiPegTransfer_s871003_codeact_high_r0

The initial response repeats a state-only execute block; cells 001 and 002 are byte-identical and advance no environment steps. The next response contains one pickup block followed by state observation. The paired approach misses both position targets at step 10, but donor descent reaches at step 15, closure through step 18 is unheld, and lift reaches at step 23 with donor holding=true. The result records 12 exposed and 12 changed intervention-window commands.

The third response contains two byte-identical carry blocks, matching cells 005 and 006. The first paired carry reaches at step 25 with donor holding; the second adds zero environment steps. The fourth response contains two byte-identical receiver-closure/donor-release handoff blocks, matching cells 007 and 008. The first receiver descent reaches at step 27, closure through step 30 remains donor-only, and donor release through step 32 establishes receiver holding=true.

The repeated handoff refreshes the receiver grasp point and approaches with an open gripper. That motion reaches at step 33 while receiver holding becomes false. Repeated closure through step 36 and donor opening through step 38 leave both arms unheld. Recovery approach reaches at step 42, closure through step 44 is still unheld, and closed-jaw lift reaches at step 46 with receiver holding=true reestablished.

The final closed-jaw transport uses two steps, ending at step 48 with reached=false and final_dist=0.001231778859801187 while receiver holding remains true. Opening the receiver for the last two steps exhausts the horizon at step 50 with native success=false and both arms unheld. Thus the trace includes successful receiver acquisition, repetition-associated loss, successful regrasp, and an unsuccessful final placement attempt, rather than an entirely unheld recovery.

All ten Python turns and finish return normally. Six online requests report 85,675 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion. Repeated blocks are present in received responses and executed cells; their model-versus-proxy origin is unresolved. The model attributes the end to insufficient settling time, but this is not independently established. No deduplicated policy, longer-horizon continuation or replacement was run.

## B2_GauzeRetrieve_s871006_codeact_high_r0

The initial open-jaw hover reaches at environment step 13. The second completed response contains two byte-identical descent/closure/lift execute blocks, matching cells 002 and 003. The first descent reaches at step 22, closure through step 26 remains unheld, and closed-jaw lift reaches at step 35 with holding=true.

The repeated block uses the stored original grasp target and descends with an open gripper. It reaches at step 47 while holding becomes false. The requested four-step closure executes the final three environment steps and ends truncated at step 50 while still unheld. No subsequent lift or goal-delivery primitive is recorded. Native success is false.

Three Python turns and finish return normally. Three online requests report 34,183 tokens with complete usage and no provider failure. All 12 attenuation-window commands are exposed and changed. This is unsuccessful horizon exhaustion after successful initial acquisition followed by a received repeated open-jaw descent and unsuccessful final closure. Repetition is already present in the service payload; its model-versus-proxy origin is unresolved. The trace is descriptive, and no deduplicated, longer-horizon or replacement execution was run.

## B2_BiPegTransfer_s871005_codeact_high_r0

The first response repeats a state-only block without physical action. Initial paired approach ends at step 8 with both positions not reached but angles reached. Donor descent also misses at step 13 (final_dist=0.0017892494272437217); closure through step 16 is unheld. The subsequent closed-jaw lift reaches at step 21 with donor holding=true. Twelve attenuation-window commands are exposed and changed.

The third received response has carry, a state-only block, and a byte-identical carry repeated as cells 005 and 007. The first paired carry reaches at step 26 with donor holding; its repeat adds zero environment steps. The fourth response repeats a byte-identical handoff block as cells 008 and 009. The first receiver hover and descent reach at steps 27 and 29; closure through step 32 leaves donor-only holding, and donor release through step 34 establishes receiver holding=true.

The repeated handoff refreshes the grasp point and opens the receiver for hover. This motion reaches at step 35 while receiver holding becomes false. Repeated descent reaches at step 37, closure through step 40 and donor opening through step 42 leave both arms unheld. Recovery approach misses position and angle at step 45 (final_dist=0.03100123477669076, angle_error=-0.16128034620794462); closure through step 46 remains unheld.

The final closed-jaw transport runs while unheld and exhausts the horizon at step 50 with reached=false and final_dist=0.043025791715676956. No successful regrasp or final release is recorded after the repeated handoff loses the established receiver grasp. Native success is false and truncated=true.

All eleven Python turns and finish return normally. Six online requests report 87,463 tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after successful donor pickup and receiver handoff, a received repeat associated with receiver loss, and unheld recovery/transport. Repeated blocks are present in the received payload; model-versus-proxy origin remains unresolved. No deduplicated policy or replacement was run.
