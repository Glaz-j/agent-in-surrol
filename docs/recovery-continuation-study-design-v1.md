# Program context for transferable recovery: study design

Status: design, not a frozen execution manifest. No seeds are reserved, native
attempts launched or model requests made by this document. The running
independent search and frozen body-refinement protocol remain unchanged.

## Question and existing evidence

Does executable continuation information improve recovery decisions beyond
public physical state and relative geometry, and can it help synthesize useful
new recovery behaviors? The initial learned selector lost four cases to simple
recovery and used no generated body in 66 mixed-condition screening cases.
Three missed decisions shared a negative leaf supported by only two training
scenes from another task. The geometric distinction is observed; the proposed
causal role of subsequent operations remains unproven.

Those screening scenes are now development evidence. They may support debugging
and explanation but cannot serve as fresh confirmation or final test data.

## First experiment: isolate the representation

Fix the simple recovery body, base action edits, checkpoint positions, native
executor, physical horizon and intervention allowance. Collect one common set
of paired intervention/continuation trials on newly frozen development scenes.
Give each learned arm exactly the same trials, whole-task outcomes, cluster
weights and learner capacity. Retain invalid attempts and all costs.

Compare:

1. The original eight public state/action features.
2. Those features plus target-to-grasp/place and tip-to-target relative geometry,
   expressed in action units. Geometry must use the same public observation
   available to every arm; no extra private simulator state.
3. The geometry representation plus structural information from the remaining
   program: the next known physical operation, gripper mode, arm relation and
   conservative indicators of conditional or opaque continuations.
4. Always using the strong simple guard, as the deployment comparator.

Feature definitions, treatment of unknown control flow and support rules must
be implemented, tested and frozen before collecting these new scenes. No task
names, seed IDs, program IDs, absolute coordinates or evaluator outcomes enter
the deployed decision. Source hashes and checkpoint indices are audit metadata,
not model features. Unknown helper calls and compound statements must remain
explicitly unknown; an AST traversal is not a claim about the executed branch.

The current layout compiler already uses immediate statement flags such as
next_move and next_grip to place boundaries. Reusing those flags as classifier
features is a baseline adaptation, not itself a new contribution. Establish
whether richer continuation structure adds anything before expanding it.

Use independent complete-episode rollouts for evaluation. A correct single-site
effect prediction does not imply correct repeated-intervention deployment.
Report paired gains/regressions, final success, steps, state queries, baseline
retention, unknown-context frequency and which body actually executed.

## Second experiment: test behavioral novelty and joint learning

Complete the published matched-feedback/no-new-feedback code-refinement stage.
Validate every submitted body, retaining failed generations and compilations.
Every changed body requires its own native effect labels. Compare fixed-library,
initial-generated-library and both refined-library portfolios with the same
chosen representation and selection mechanism. Keep discovery/model ceilings
and physical constraints equal; report realized costs separately.

Joint synthesis is supported only if new bodies are used and contribute to
complete tasks that the fixed library cannot solve, or achieve comparable
success at lower total cost. A differing source AST, a repaired local state,
or a generated library whose dispatcher selects only the fixed baseline is
insufficient. Report body-disable ablations on the same frozen test cases.

## Scale and decision gates

- Start with a small fresh-seed preflight to verify instrumentation, full-prefix
  pairing and offline/compiled decision agreement. Any inspected cases become
  development data, irrespective of whether their outcomes are favorable.
- Freeze ten development initial seeds before the main fit, plus disjoint
  calibration and cross-program scenes. Three independent generation searches
  screen reproducibility; expansion to ten remains conditional on the existing
  preregistered search gate, not on a hand-selected winning run.
- Freeze the final ten-task by ten-normal-scene benchmark separately. Perturbed
  conditions have separate denominators and are not mixed into the normal 100.
- Introduce a second robotics environment after transferable behavior passes
  the mechanism and stability checks. Report unsupported tasks and fallbacks.

Prefer success/physical-cost and success/discovery-cost comparisons over a
single convenient weighted score. Keep the existing frozen utility for existing
studies. Any new objective or success noninferiority margin must be declared
before the corresponding new study. If geometry alone explains the gains,
retain it as an engineering correction and revise the research hypothesis.

See the [novelty audit](recovery-discovery-novelty-audit-v1.md),
[complete pilot](../results/recovery-joint-pilot-v1-20261115/README.md), and
[frozen refinement protocol](recovery-joint-refinement-v1.md).
