# Batch 064: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **29 native successes and one unsuccessful physical execution**.
No host/provider interruption or unknown usage occurs in this batch. The
unsuccessful attempt has a source-verified review.

The [validated review JSON](cause-review.json) has SHA256
`d724c231489d1d883857fad693f606aa297cf113564a06e76596eeb9c2c9c6d3`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| GauzeRetrieve 871002, CodeAct high | 50 | 0 | Unsuccessful horizon exhaustion |

The first received response contains two AST-equivalent but byte-different
pickup blocks. Both read fresh state, so the second block computes new grasp
and hover coordinates from the already-lifted object. The first lift establishes
holding; the repeated open-jaw hover loses it. Later motions reach their local
targets while unheld before the final lift exhausts the horizon. No goal-delivery
command executes.

Source equivalence is distinguished from byte identity. The received-payload
boundary does not identify upstream model generation versus proxy transformation.
No deduplicated program or replacement attempt was evaluated.

## B1_GauzeRetrieve_s871002_codeact_high_r0

The first completed response contains two AST-equivalent but byte-different state-read/hover/descent/closure/lift blocks, matching cells 001 and 002. Each reads fresh state and recomputes grasp geometry. These are not byte-identical-block observations.

The first hover and descent reach at steps 8 and 17. Closure through step 21 is unheld, and the closed-jaw lift reaches at step 30 with holding=true. The second block reads that lifted state and commands an open-jaw hover to a refreshed higher target, which reaches at step 34 with holding=false.

The repeated descent reaches its refreshed target at step 43 while unheld, closure through step 47 remains unheld, and the final lift uses the last three steps, ending at step 50 with reached=false, final_dist=0.11538269974982782 and no holding. Native success is false with truncation. No goal-delivery command executes.

Both Python turns and finish return normally. Two online requests have 24,165 reported tokens with complete usage and no provider failure. This is unsuccessful horizon exhaustion after loss of an established grasp during repeated open-jaw approach. Equivalent code can command different coordinates because it reads fresh state. The received response already contains both blocks; model versus proxy origin remains unresolved. No deduplicated policy or replacement was run.
