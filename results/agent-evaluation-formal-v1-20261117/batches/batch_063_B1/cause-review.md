# Batch 063: complete trace-linked failure review

This B1 batch contains 30 attempts over six registered scenes at requested
high effort: **28 native successes and two unsuccessful physical executions**.
No host/provider interruption or unknown usage occurs in this batch. Both
unsuccessful attempts have source-verified reviews.

The [validated review JSON](cause-review.json) has SHA256
`2bbd90a4f7d6040d2b0f5c8dd5f12fce795997023e40bd2740a9c33212fd144e`. See [batch findings](findings.md) and the sealed
[evidence archive](evidence.tar.gz). All cases carry the registered
[source-amendment receipts](../../amendments/README.md). No prior failure is
replaced. This is partial B1 coverage, not the full wording-panel comparison.

| Configuration | Steps | Remaining | Observable ending |
|---|---:|---:|---|
| NeedleRegrasp 871006, CodeAct high | 46 | 4 | Incomplete normal return |
| NeedleRegrasp 871006, CaP high | 21 | 29 | Incomplete normal return |

Neither attempt establishes receiver holding at sampled primitive ends.
CodeAct repeats its receiver approaches and closure before releasing the donor;
the repeat does not destroy an established receiver grasp. After donor release,
a goal-correction motion reaches while unheld, and the agent returns with four
steps left. Its insufficient-budget explanation is agent testimony, not a
counterfactual impossibility proof. Repetition is already present in a received
response; model versus proxy origin remains unresolved.

CaP reaches its approach, retreat and recovery-lift targets without establishing
receiver holding after donor release. Its holding check returns before delivery.
Geometric completion and unused steps do not establish native task success or
successful alternative recovery.

## B1_NeedleRegrasp_s871006_codeact_high_r0

Paired positioning reaches both targets at step 12 while donor holding=true. The third completed response contains two byte-identical receiver hover/descent/closure blocks, matching cells 005 and 006. The first hover ends at step 17 unreached (final_dist=0.0012659827875574356), descent reaches at step 21, and closure through step 25 leaves donor-only holding.

The repeated block reads fresh grasp geometry, adding thirteen more environment steps before donor release. Its hover and descent end unreached at steps 30 and 34, with final_dist=0.001565079232903193 and 0.0013016163941464945; closure through step 38 still leaves donor-only holding. No sampled primitive-end state establishes receiver holding in this attempt. The repeat therefore does not destroy an already established receiver grasp.

The later paired open-donor retreat/receiver-hold command reaches both tool targets at step 39, but both arms become unheld. A subsequent closed-jaw goal-correction motion reaches its tool target at step 46 while unheld. The agent then finishes with native success=false, four steps remaining and no truncation.

All eight Python turns and finish return normally. Five online requests have 67,080 reported tokens, complete usage and no provider failure. This is an incomplete normal return after unsuccessful receiver acquisition, repeated approaches, donor release and unheld goal motion, not horizon exhaustion. The final agent claim that four steps are insufficient does not prove that every alternative recovery is infeasible.

Repetition is already in the received service response. Available records do not distinguish upstream model generation from proxy transformation, and no deduplicated policy or replacement was run.

## B1_NeedleRegrasp_s871006_cap_high_r0

Paired positioning reaches both targets at step 6 while donor holding=true. Receiver hover and descent reach at steps 11 and 12. Receiver closure through step 16 leaves donor-only holding; donor release through step 17 leaves both arms unheld.

The paired donor-retreat/receiver-hold motion reaches both tool targets at step 20 while both arms remain unheld. A closed-jaw receiver lift reaches at step 21 without establishing holding. The explicit holding check at lines 120-122 returns before delivery at line 124 onward.

Final native success is false with 29 steps remaining and no truncation. This is an incomplete normal return after unsuccessful handoff and local recovery, despite geometric completion of the sampled motion targets. The remaining budget does not establish a successful alternative recovery.

One policy-generation request has 12,953 reported tokens, complete usage, no helper-generation or outer repair request, and no provider failure. The single Python turn and finish return normally. No modified policy or replacement was run.
