# Batch 051: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **27 native successes and three unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Every
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`2e88964990baf8719e90ad7038d910ac6d1527ac82603629f66dfac13906a81a`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md); no prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| PegTransfer 871002, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| GauzeRetrieve 871008, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |
| NeedleRegrasp 871000, CaP high | 24 | 26 | Incomplete normal return |

The CodeAct pickup failures first establish holding, then lose it during
repeated open-jaw actions already present in received responses. The PegTransfer
initial repeated hover uses no additional environment step; later repeated
pickup is distinguished from that zero-step observation/approach sequence.
The GauzeRetrieve repeat re-reads state and commands refreshed coordinates,
showing that identical code need not command identical targets.

CaP reaches its handoff approaches but does not establish receiver holding
after donor release, retreat, extra closure and lift. Its holding check returns
before delivery with 26 steps remaining. A remaining budget is not proof of a
successful counterfactual recovery. The received-response boundary does not
separate upstream model generation from proxy transformation.

## B1_PegTransfer_s871002_codeact_high_r0

The first received response contains two hover blocks with AST-equivalent but byte-different source, each refreshing state. The first hover reaches at step 10; the second reaches its refreshed target with zero additional environment steps. This initial repeated hover does not itself consume physical budget.

Descent reaches at step 19, closure through step 23 leaves holding=false, and the closed-jaw lift reaches at step 32 with holding=true. The second received response contains two byte-identical descent-closure-lift execute blocks, matching executed cells 003 and 004.

The repeated open-jaw descent ends at step 43 with reached=false and angle_reached=false, final_dist=0.011035970598907062, and holding=false. Closure through step 47 remains unheld. The repeated lift exhausts the horizon at step 50 with reached=false, final_dist=0.10432546094506508, and holding=false. Native success is false and no delivery command executes.

All four Python turns and finish return normally. Three online requests have 35,910 reported tokens with no unknown usage or provider failure. This is unsuccessful horizon exhaustion, not a host startup error.

Repetition is already present in the received service payload. These records do not distinguish upstream model generation from proxy transformation. No deduplicated policy, replacement or counterfactual was run.

## B1_GauzeRetrieve_s871008_codeact_high_r0

The first received response contains two byte-identical state-read, hover, descent, closure and lift execute blocks, matching cells 001 and 002. Each re-reads state and computes fresh grasp coordinates; identical source therefore need not command identical coordinates.

The first hover and descent reach at steps 7 and 16. Closure through step 20 leaves holding=false, and the closed-jaw lift reaches at step 29 with holding=true. The repeated block then reads the lifted state and commands an open-jaw hover; it reaches at step 33 with holding=false.

The repeated descent reaches its refreshed target at step 42 but remains unheld, closure through step 46 remains unheld, and the repeated lift exhausts the horizon at step 50 with reached=false, final_dist=0.09552395005861897, and holding=false. Native success is false and no delivery command executes.

Both Python turns and finish return normally. Two online requests have 24,066 reported tokens with no unknown usage or provider failure. This is unsuccessful horizon exhaustion after loss of an established grasp, not an initially unsuccessful pickup or a host startup error.

The repeated code is already present in the received service payload. The logs do not establish whether upstream model generation or proxy transformation produced it. No deduplicated policy, replacement or counterfactual was run.

## B1_NeedleRegrasp_s871000_cap_high_r0

Paired centering reaches at step 6 while the donor holds. Receiver hover and descent reach positional and angular targets at steps 10 and 11. Receiver closure through step 15 leaves receiver holding=false while the donor holds. Donor opening through step 17 leaves both arms unheld.

The paired donor retreat and receiver hold both reach their tool targets at step 21, but receiver holding remains false. An additional two-step receiver closure ends at step 23 without holding; a closed-jaw lift reaches at step 24 and remains unheld.

The policy explicitly checks the receiver holding flag after that recovery lift and returns at lines 111-112. Its subsequent delivery loop at line 114 onward is not executed. The final native verdict is false with 26 steps remaining and no horizon truncation. The remaining budget does not establish that another recovery would have succeeded.

One policy-generation request has 12,866 reported tokens, no helper-generation or outer repair request, complete usage and no provider failure. The single Python turn and finish return normally. This is an incomplete normal return after unsuccessful handoff and recovery, not a service interruption or budget exhaustion. No modified policy or replacement was run.
