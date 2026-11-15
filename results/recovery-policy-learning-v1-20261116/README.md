# Policy-relative learning changes fixed recovery allocation; generated bodies add no behavior

All **684 native executions** pass the complete audit, including paired states,
source reconstruction, all 24 fitted body-value models, deployed selections,
receipts and costs. No generated library passes the frozen expansion gate.

On the twelve fresh development-validation cases, simple recovery and every
learned library achieve **12/12**. The generated libraries select **zero new
bodies**, including zero-step invocations. Within each training condition,
adding either matched-feedback or no-new-feedback bodies leaves the complete
physical actions, semantic public-query traces and final states identical to
the fixed-only library on all twelve cases. The separate read-only comparison
verifies all 96 such trajectory pairs; those are not new native executions.

| Controller / training condition | Successes / 12 | Physical steps | Public queries |
|---|---:|---:|---:|
| Original program | 2 | 528 | 80 |
| Simple recovery control | 12 | 513 | 139 |
| `nn`: fixed / matched / unfed | 12 each | 513 each | 139 each |
| `ns`: fixed / matched / unfed | 12 each | 503 each | 133 each |
| `sn`: fixed / matched / unfed | 12 each | 505 each | 135 each |
| `ss`: fixed / matched / unfed | 12 each | 506 each | 135 each |

The two letters specify the recovery policy before and after a selected
training intervention: `n` means none, `s` means simple. They describe how the
training states and complete-continuation targets were collected, not a fixed
two-phase test-time schedule. The validation programs deploy the fitted
selector. All learned libraries and the simple control share the historical
base action edits and checkpoint layout. The original-to-simple difference is
therefore not an isolated estimate of recovery-body value.

The lowest-cost condition, `ns`, saves ten steps (1.95%) and six queries (4.32%)
relative to simple recovery, with the same successes on these twelve cases.
Its fixed-only library attains the same saving. These small development gains
do not meet the generated-library requirement of at least 10% fewer steps
than the cheapest fixed reference, no query increase and actual new-body use.
All eight generated-library admission decisions remain false. The ten-seed
extension, reserved final screen and source-transfer evaluation were not run.

## What changed in the learned behavior

Simple recovery executes eleven fixed-simple bodies across validation. `nn`
also executes eleven; `ns` executes five; `sn` executes seven; `ss` executes five
fixed-simple bodies plus one fixed-historical body. These counts and choices
are identical with or without the generated bodies within each condition.
The observed improvement is allocation among existing behaviors, not an
automatically discovered new physical capability.

Training contains one independently identified scene/checkpoint where retaining
later simple recovery changes three body-specific targets from nonpositive to
positive: `train-p0-s2002-mixed`, checkpoint 1, for fixed-simple,
fixed-historical and matched body 0. This is **one scene/checkpoint**, not three
independent recovery successes. It supports the dependence of intervention
value on continuation, but does not establish a generated-body advantage.
Matched body 0 has some positive training labels under simple roll-in; it is
nevertheless never selected during the fresh-scene validation.

A second read-only analysis compares all **288 generated-body training targets**
to skipping and the two fixed bodies at the same reached state. No generated
body has a unique task success or a higher continuation value than the best of
those three choices. Matched body 0 has positive examples in two (`sn`) or
three (`ss`) scene clusters, so the absence of a new capability cannot be
explained simply by every positive example belonging to one cluster. The
pointwise best fixed choice is an analytical upper envelope, not an executable
baseline. Within the measured probes, these findings favor revising what the
generator can repair over merely loosening the selection threshold.

## Scope, costs and decision

Training uses three known programs, two fresh development scene seeds and the
mixed condition (six scenes). Validation uses the same programs, two different
scene seeds and strong/mixed conditions (twelve cases). These tests are not the
normal ten-task by ten-scene benchmark and do not establish unseen-program
transfer. The observation features retain the previously frozen interface;
later fresh-holding or source-binding interfaces are not retroactively part of
this experiment.

New cost: **684 attempts, 30,254 physical steps, 8,052 public queries, zero new
model calls**, no invalid executions and no unknown-cost episodes. There are
12 shared references, 504 training probes and 168 validation executions. Shared
controls are charged once in this total. A standalone training run for one
condition would cost 60 attempts for the fixed library or 96 for either
generated library; generated-library discovery is not a free comparison.

Earlier generation remains additional: the initial and refinement audits
account for three model attempts and **99,127 known tokens**. The earlier
682-execution pilot and other diagnostics/discovery are also additional and
are linked in the full audit; these numbers are not presented as a complete
end-to-end project cost.

Do not expand this candidate family merely by adding seeds. Retain the fixed
selector result and investigate whether program-state repair supplies a
missing behavior above strong fixed refresh and physical-recovery controls.
The separate joint-state diagnostic remains a mechanism test, not evidence
that this negative generation result has been overturned.

Evidence: [complete audit](final-audit.json),
[native behavior comparison](behavior-comparison.json),
[paired training-body comparison](training-body-comparison.json),
[raw executions and fitted models](../../runs/recovery-policy-learning-v1-20261116),
[frozen protocol](../../docs/recovery-policy-learning-v1.md),
[primary auditor](../../scripts/report_recovery_policy_learning.py),
[behavior comparison script](../../scripts/analyze_recovery_policy_learning.py).
