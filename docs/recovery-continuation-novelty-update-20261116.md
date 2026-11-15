# Recovery novelty update after the shared-prefix experiment

Checked against primary sources on 2026-11-16. This note changes the research
decision, not the frozen running protocols or their admission thresholds.

## Additional overlap with existing work

- **ReSYNC**, *Recover, Discover, Plan: Learning Skills and Concepts from Robot
  Failures*, jointly learns recovery policies and relational predicates, then
  refines its abstract planning model to generalize beyond the original failure.
  Its project describes counterfactual dreaming and reuse in new task roles.
  Recovery plus applicability/concept learning is therefore not a sufficient
  novelty claim. [Paper, v2](https://arxiv.org/abs/2606.18328v2),
  [authors' project](https://jaraxxus-me.github.io/ReSYNC/).
- **ACRO**, *Actor-Critic Rollout Orchestration*, estimates continuation and
  re-entry success for a frozen VLA and physically retracts toward a selected
  state under the remaining execution budget. Evaluating an intervention by
  whether the original policy subsequently finishes, and charging recovery
  motion against the same budget, are already established mechanisms.
  [Primary paper](https://junhoo-lee.github.io/ACRO/assets/paper/acro-preprint.pdf).
- **NeSyCR**, *Cross-Domain Demo-to-Code via Neurosymbolic Counterfactual
  Reasoning*, uses symbolic counterfactual states and verifiable procedural
  revisions to adapt generated robot code across domains. Program-level
  reasoning and counterfactual repair also cannot stand alone as novelty.
  [Paper](https://arxiv.org/abs/2603.18495).

These supplement the previously checked ASPIRE, EmbodiedRSI, DiMuRe, LOGIV,
RoboRepair and DynaFix boundaries in
[the source-context feasibility note](recovery-program-context-feasibility-v1.md).
Differences in code versus neural representation do not by themselves establish
an algorithmic advance over these methods.

## What the new evidence supports

The [72-control study](../results/recovery-rebinding-controls-v1-20261116/README.md)
found that blind refresh can overwrite an intentional reference height. Its
mechanism gate failed because some controls also changed action 5 before the
step-6 displacement; the failed audit is retained.

The [36-run shared-prefix diagnostic](../results/recovery-rebinding-prefix-v1-20261116/README.md)
passes its complete audit. A fixed open-jaw refresh rule activated after the
predefined boundary, combined with simple endpoint continuation, solves all
six clean and all six shifted cases. This is a scheduled diagnostic on exposed
scenes, not a learned fault detector. The earlier remaining handoff failure
does not demonstrate a missing physical skill: a different fixed timing solves
it. Do not generate additional complexity solely to fit that one failure.

## Candidate distinction requiring actual implementation and testing

The unresolved program-specific question is whether recovery must repair both
physical state and the numerical assumptions stored in the remaining code,
while preserving reference values that intentionally encode the original plan.
The current paired-body compiler supports physical interventions under fixed
refresh; **it cannot write arbitrary source bindings**. Its tests are interface
evidence, not evidence for joint physical/program-state repair.

A prospective extension would expose explicit, validated binding edits and
their dependency context, separately from bounded physical actions. Controlled
experiments should compare continuation, binding-only changes, physical-only
changes and their combination from the same reached state. A useful learned
repair must outperform generic refresh, fixed timing, geometry correction,
dependency-guided repair and feedback-driven whole-program revision with equal
observation/edit access. This is a hypothesis to test, not a claim that prior
work lacks all of these capabilities.

Transfer must include unseen source programs, variable renaming and changed
program structure. Merely recognizing a task, seed, checkpoint index, or one
known fault schedule is insufficient. Synthesis and applicability need separate
causal replacement checks: a generated body that is never selected contributes
no new behavior; a selected body whose replacement leaves results unchanged
has not established a new capability either.

Keep additional disturbances prospective and physically motivated. Freeze their
distribution before outcomes; retain skipped, invalid and unrecoverable cases
in accounting. Do not keep increasing difficulty until a favored method wins.
The separate normal 100-case benchmark, independent-search stability and a
second environment remain required later evidence, not substitutes for a
demonstrated mechanism at this stage.
