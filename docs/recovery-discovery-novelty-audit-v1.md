# Recovery discovery: mechanism-level literature audit

Checked 2026-11-15 against primary project pages and paper text. This note
informs the next algorithm; it does not change the frozen ablation protocol.
The proposed synthesis/applicability method has not yet been implemented or
validated, and the current fixed-winner study is a mechanism experiment.

## Established mechanisms that are not new contributions

| Work | Relevant existing mechanism | Consequence for this project |
|---|---|---|
| [SPIBB, ICML 2019](https://proceedings.mlr.press/v97/laroche19a.html) | Retain baseline behavior in uncertain regions when learning from fixed data. | Context support plus baseline retention is a borrowed reliability principle, not a new contribution. Our paired-effect selector does not inherit SPIBB's MDP safety guarantees. |
| [ASPIRE](https://research.nvidia.com/labs/gear/aspire/) | Execution traces guide code revision, evolutionary search and reusable skill accumulation. Its evaluation separates debugging from held-out seeds and studies skill transfer. | Feedback-driven code improvement and transferable skill storage are baselines, not sufficient novelty. |
| [EmbodiedRSI v2, sections 3.2 and appendix H](https://arxiv.org/html/2610.10498v2) | Code-only, skill-only and joint hypotheses are compared from common initial states. Their joint gain informs a hypothesis graph; expected information gain divided by experiment cost selects trials. | Paired ablations and cost-aware exploration cannot themselves be claimed as new. Our existing acquisition function is a kernel heuristic, not a reproduction of their posterior/VOI method. |
| [DiMuRe, sections IV-B through IV-D](https://arxiv.org/html/2611.04226v1) | Phase evidence and method preconditions route execution through program reuse and predefined recovery skills. Physical-step ceilings explicitly reserve budget for completion. | Applicability checks, hierarchical recovery and reserving continuation budget are already covered. A learned rule must establish a useful improvement over fixed rules. |
| [AgentChord, sections III-C through III-E](https://arxiv.org/html/2605.11951v1) | Anticipated recovery branches are inserted into a task graph and compiled with monitors before execution. | Pre-generated corrective code with low-latency triggers is not sufficient differentiation. |
| [Teaching a Tree to Recover, sections 3.1, 3.2 and appendix B](https://arxiv.org/html/2610.39775v1) | A teacher selects predefined navigation recoveries; a tree learns matching rules. Counterfactual replay labels interventions and retires unhelpful rules. The replay modifies later supervision, checks prefix agreement and excludes drifted labels. | Beneficial/unnecessary/harmful labels and learned triggers are directly overlapping mechanisms. A tree over a fixed recovery library is a necessary comparator for our proposed approach. |
| [RESCUE, abstract](https://arxiv.org/abs/2610.13516) | Restores simulator and policy checkpoints to compare interventions, identify recoverable checkpoints and measure task-completion cost. Recoverability depends on the state and intervention together. | Counterfactual intervention value, downstream cost and the distinction between alarm accuracy and useful recovery are established mechanisms. Our replay-based evidence must not be described as inventing these concepts. |
| [Imagining Recovery / CoRe, abstract](https://arxiv.org/abs/2608.14822) | Imagines a frozen VLA's continuation from a recent viable state using synthesized observations, then realigns robot and scene to rejoin it. | Considering the continuation and preserving completed progress are not sufficient differentiation. A proposed code-based method must establish what executable program structure contributes beyond geometry and continuation-aware recovery. |

## Refined hypothesis to investigate

The remaining question is whether **jointly changing executable multi-step
recovery programs and their applicability regions** yields reliable transfer
that cannot be obtained by selecting from a fixed action library or by generic
program resampling. This is a hypothesis, not an established novelty claim.
Adding a code generator to a classifier alone is not enough to demonstrate it.

Proposed learning targets should use complete downstream task outcomes and
costs under a common physical budget. Pairing should preserve the original
program continuation and verify the pre-intervention prefix; a change to later
supervision changes the counterfactual being estimated and must be explicit.
State features must be observable and relative to the local program operation,
without task identifiers, scene seeds or fixed-coordinate dispatch.

The mechanism must support revising actual recovery behavior, including bounded
multi-step sequences, when no current recovery works. It should also be able to
reduce a recovery's applicability when it harms otherwise successful episodes.
Evidence of a useful mechanism would include gains on withheld source programs
and task families, and success on cases that the fixed recovery set cannot solve.

## Required distinctions and controls

- Fixed action library plus learned trigger, including a clearly labelled
  adaptation of tree distillation/retirement to the same PyRUA interface.
- Generated recovery code with a fixed trigger, and generated code plus a learned
  trigger. Include the current simple continuation and historical winner.
- Local progress labels versus complete continuation-outcome labels; keep native
  evaluator outcomes outside the deployed controller's input.
- Matched feedback, static guidance, mismatched feedback and resampling under
  common model/rollout ceilings. Three independent generation-search runs remain
  required; replaying random selections on one data bank does not satisfy that.
- Transfer without new test-time fitting, and full accounting of discovery,
  counterfactual executions, failures, validation and deployment costs.

A port of a paper's decision mechanism to our interface must be called an
adaptation, not its official benchmark result. Implementations and data access
need to be compared before asserting a faithful reproduction. If joint synthesis
does not outperform these controls or reduce discovery cost, revise the mechanism
rather than presenting the combination as a new general algorithm.

## Evidence-driven refinement after the initial body pilot

The complete pilot did not establish a generated-library gain: the fixed and
generated learned portfolios produced identical trajectories on all 66 screening
cases and selected no generated recovery body. Simple recovery completed 65/66;
both learned portfolios completed 61/66. These are mixed-condition screening
results, not the final normal-scene benchmark.

The post-hoc operation-aliasing diagnostic identified two negative PegTransfer
training examples behind three missed NeedlePick interventions. Both training
examples succeeded with and without recovery; their negative utility came from
extra resource use. Their target was above the cached grasp point, whereas the
three missed interventions had targets near that point. This motivates testing
geometry and subsequent program operations separately. It does not establish
that future code is necessary, or that an added geometric feature is novel.

The next mechanism comparison should hold recovery bodies, action edits,
checkpoint placement, evidence and model capacity constant. Compare the original
observable state representation, added public relative geometry, and geometry
plus a task-independent abstraction of subsequent executable operations. A
geometry-only improvement is a useful correction but not evidence of program
understanding. Joint body/applicability synthesis must subsequently demonstrate
fresh complete-task gains attributable to actually executed new bodies.
