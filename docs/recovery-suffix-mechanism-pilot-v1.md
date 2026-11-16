# Next recovery mechanism pilot: explicit source continuation information

Status: implementation design, not a frozen native experiment. No new seeds or
robot/model budget are reserved by this document. The completed 48-attempt
refinement screen stays closed, and the independent-search study keeps running
under its existing protocol.

## Why the next experiment changes

All four refined bodies fail the original expansion criterion; the best reaches
one of three fault completions while the single-tolerance hand-written control
reaches two. The new static representation has passed source-renaming and
dataflow tests, but finds no extra target-binding reads on the exposed sources.
Therefore neither another prompt round nor the existence of a new parser is
evidence of a better recovery algorithm.

The question is whether the remaining program changes which *joint physical
and binding repair* helps completion, after accounting for public geometry,
attachment, current action, execution stage and remaining budget.

## Required paired mechanism before learning

Use development source programs to propose pairs with the same task objective
and shared execution prefix but different future uses of a saved value. A
candidate construction is to hoist a historical-height expression into a saved
scalar in one program while retaining the expression in the other. This is a
proposed source transformation, not a proven semantics-preserving rewrite.

Before accepting a pair, reconstruct source dataflow and verify that its
unintervened native actions, state queries and whole-task outcome agree. At the
chosen recovery boundary require identical complete physical-action prefixes,
public observations, current motion arguments, elapsed steps and remaining
budget. Any extra saved variables and both suffixes must be explicit. Literal
task names, source IDs and fault schedules cannot enter the recovery policy.

Preserve the original task goal, horizon and legal API. The transformation must
not create a different goal merely to make the optimal recovery differ. Keep
every proposed pair and any parity/compilation rejection in the denominator.
These constructed pairs diagnose a mechanism; they cannot establish transfer
to independently generated native programs.

At each valid pair, compare the same finite repair alternatives, including no
repair, the strongest fixed controller, physical-only repair, binding-only
repair and their fixed joint combination. Physical histories and suffix
policies must stay paired within each intervention comparison. Labels use full
task completion and realized costs, not local attachment or endpoint distance.
Replay does not imply free simulator branching: every native trial is charged.

Look for a crossing: different interventions are beneficial for the two
continuations at matched observable states. If one fixed intervention dominates
both, this pair supplies no evidence that continuation information is needed.
Do not select only pairs with favorable crossings for a reported held-out rate.

## From mechanism to an automatic method

After a valid crossing and useful fixed-library headroom are demonstrated,
freeze a shared generic recovery interface that receives physical state,
remaining budget and the source-derived continuation representation. Source
identifiers, private variable names and statement indices remain audit-only.
The current prototype is not that runtime interface and is not deployed.

Compare state/geometry/budget, those inputs plus execution-stage features, and
those inputs plus explicit continuation dependencies. Give these arms the same
paired episodes, fitting capacity, candidate library and discovery budget.
Unknown suffixes are explicit inputs with a declared fallback; do not exclude
them from task coverage. A literal step cap is not a guarantee that the suffix
can finish within that cost.

Only then allow automatic synthesis of new multi-step bodies and binding
repairs. Compare fixed-library selection with generated-library selection,
disable the generated bodies in an ablation, and retain matched/no-feedback
controls plus equal-budget random search. Independent code searches and scene
seeds remain separate units. Passing a static parser test cannot satisfy any
recovery, stability or transfer gate.

The main admission criterion remains a stable gain over random search and
strong simple recovery under equal budget limits, or comparable completion at
lower total discovery cost, followed by cross-program transfer. Only after that
freeze the ten-task by ten-scene normal evaluation, separate perturbation
evaluation and independent-environment test.

## Immediate implementation work

1. Implement and audit the proposed source-pair constructor; verify native
   parity before acquiring any intervention labels.
2. Publish the concrete pair inventory, operation library, all budget limits,
   native runner and complete-case gate before execution.
3. Collect all admitted and rejected pair outcomes, then decide whether
   continuation-conditioned synthesis has actual headroom.

Related evidence: [full refinement screen](../results/recovery-grasp-refinement-screen-v1-20261116/README.md),
[source representation preflight](../results/recovery-suffix-context-preflight-v1-20261116/README.md),
[earlier continuation-policy preflight](../results/recovery-continuation-preflight-v1-20261115/README.md),
and [novelty boundaries](recovery-continuation-novelty-update-20261116.md).
