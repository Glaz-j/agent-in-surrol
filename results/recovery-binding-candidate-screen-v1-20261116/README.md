# Generated binding policies reproduce fixed behavior; no candidate passes the gate

All **54 native executions** pass the complete source, decision, write,
initial-state, disturbance and receipt audit. All six scheduled scenes remain
in every arm: three existing development programs, seed 1804, clean and shifted
conditions. This is a development screen, not new-source transfer.

| Controller | Successes / 6 | Physical steps | Public queries |
|---|---:|---:|---:|
| No binding edit, with simple physical recovery | 4 | 238 | 110 |
| Fixed direct-position refresh | 6 | 233 | 110 |
| Fixed coordinate-only xy refresh | 6 | 233 | 110 |
| Fixed full refresh | 5 | 253 | 106 |
| Fixed open-jaw refresh | 6 | **232** | 110 |
| Paired-feedback candidate 0 | 6 | 233 | 110 |
| Paired-feedback candidate 1 | 6 | 233 | 110 |
| No-outcome candidate 0 | 6 | 233 | 110 |
| No-outcome candidate 1 | 3 | 259 | **109** |

The four frozen provisional expansion gates are **all false**. The lower query
count of an unsuccessful policy is not a task-equivalent efficiency gain. No
candidate exceeds the strongest fixed control in successes or saves 10% of
its physical steps. The open-jaw control has multiple binding-update
opportunities; generated policies retain their one-site budget, as declared.

## What the generated programs actually changed

Read-only analysis verifies 48 candidate/control trajectory pairs. Feedback
candidate 0 has **exactly the same six complete trajectories** as fixed partial
refresh. Feedback candidate 1 and no-outcome candidate 0 each have **exactly the
same six complete trajectories** as fixed xy refresh. Equality includes physical
actions, semantic public-query records, final state and outcome, not just score
or aggregate cost. Both fixed partial and xy solve all six scenes, although
their actions differ in two of them.

The generated bodies do sometimes choose different binding writes: each of
these three candidates differs from its trajectory-equivalent fixed comparator
in two cases. Those differences add no physical behavior here. All observed
commits change at least one numeric source value; absence of new capability
cannot be explained by counting only zero-value writes.

No-outcome candidate 1 has three regressions relative to fixed partial:

- In shifted NeedlePick and PegTransfer it retains the grasp target where the
  fixed rule refreshes it. The first action differences occur at steps 8 and 10.
- In clean BiPegTransfer it refreshes the derived handoff height instead of
  preserving it. The first action difference occurs at step 19.

At these first write differences, both controllers share the policy input,
before/fresh values and preceding physical actions. These are descriptive
on-policy contrasts; downstream policies also differ, so this analysis does
not isolate the causal effect of one variable or threshold. There was one
generation request per condition, insufficient to establish feedback superiority.

## Costs and research decision

New execution cost: **54 attempts, 2,147 physical steps, 985 public queries,
zero online model calls, zero invalid executions**. The separate candidate
generation cost is **two calls and 18,834 provider-reported tokens**, including
both original v1 interface rejections. The symmetric v2 compatibility revision
changed no model output. Earlier 48-run training and 24 interface/correction
attempts, and all earlier discovery costs, remain additional.

Do not expand these four candidates to the final benchmark on this evidence.
Their current successful behavior is already available in fixed rules. The
next source-acquisition protocol collects six independent native programs as
**development material**, retaining failures, duplicates and unsupported source
structures. It tests the adequacy of the current representation and problem
coverage; it does not admit the present candidates or establish transfer.

[Complete audit](final-audit.json) ·
[First-divergence analysis](behavior-analysis.json) ·
[Raw executions](../../runs/recovery-binding-candidate-screen-v1-20261116) ·
[Frozen screen protocol](../../docs/recovery-binding-candidate-screen-v1.md) ·
[Original generation and costs](../recovery-binding-policy-generation-v1-20261116/README.md) ·
[New-source acquisition protocol](../../docs/recovery-fresh-source-acquisition-v1.md)
