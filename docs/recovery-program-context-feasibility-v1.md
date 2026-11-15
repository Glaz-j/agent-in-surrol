# Program context for transferable recovery: feasibility and next decision

Inspected 2026-11-16. This note records an interface audit and a prospective
mechanism comparison. It does not modify either running experiment, allocate
new scene seeds, or claim a new validated algorithm.

## What the current experiments actually test

The audited refined-body prefix completed 328 executions. On its twelve
development-validation cases, simple recovery solved nine and the learned
fixed library solved ten. All three generated libraries matched the fixed
library's physical actions and executed no generated body. The expansion gate
for that experiment remains closed. See
[the complete result](../results/recovery-refined-body-prefix-v1-20261115/README.md).

The twelve-execution continuation diagnostic found that one early intervention
changed from unhelpful to useful when later simple recovery remained enabled.
This is a learning-target observation on an exposed case. The fresh-scene
policy-relative study is collecting independent development evidence; its
results must be audited before drawing fitted-policy conclusions. No outcome
from that ongoing collection selects the program inventory below.

## Concrete implementation constraints

1. `repro/recovery_joint/compiler.py:validate_body` restricts generated bodies
   to public recovery arguments and locally assigned names. `global` and
   `nonlocal` are rejected. The native `pl_repair` function receives the current
   move target, state, action parameters and budget, not a declared binding map
   for source variables or a remaining-program representation. Mutable argument
   aliases are not a general, validated source-variable repair interface.
2. The continuation compiler preserves the original source statements. Its
   interventions replace the local monitor and recovery body. Consequently the
   current study cannot demonstrate program-variable rebinding or statement
   rescheduling, and must not be described as doing so.
3. `apply_initial_geometry` runs at step zero, before source-program execution.
   Existing action attenuation happens during execution, but fixture translation
   does not. A program can observe the translated geometry normally. This does
   not test a coordinate becoming stale after the program reads it.
4. The repository already has a conservative static dependency analyzer. Reuse
   it to expose source slices; do not present dependency-graph construction as
   an algorithmic contribution. Its compound statements and alias effects are
   explicitly uncertain.

## Read-only inventory of the three exposed training programs

The inventory reads only parent program files 0, 1 and 2 from the frozen
policy-relative study. It does not read source-generation finish claims as
labels, development rollout outcomes, reserved final scenes, or held-out source
programs. Files and implementation are hashed in the
[inventory](../results/recovery-program-context-inventory-v1-20261116/inventory.json).

| Program | Action statements | With prior observation dependencies | With intervening action statements |
|---|---:|---:|---:|
| NeedlePick | 5 | 4 | 3 |
| PegTransfer | 6 | 4 | 3 |
| BiPegTransfer | 12 | 8 | 4 |

These are static source-statement counts, not executed actions or stale-value
counts. A prior observation may remain valid, and an intervening action need
not invalidate it. An unassigned `print(robo.state())` does not rebind a previous
`g = np.array(s.grasp_point)`. Conversely, assigning a new observed placement
point changes that dependency. The inventory regression checks distinguish
those cases and explicitly flag compound source slices.

## Refined research question

Can executable program dependencies help synthesize a recovery that repairs
the assumptions needed by the remaining program, while preserving intentional
reference values and already completed progress?

Refreshing every value is a serious baseline. An old observation is not always
a bug: a stored reference height or relative offset can encode the intended
plan. A useful method must decide which dependencies to refresh, which to keep,
and which physical actions are needed, rather than merely request another state.
At this stage the inventory proves neither that this distinction is needed in
our tasks nor that a model can learn it.

Two coupled experimental components are proposed:

- Synthesize a bounded repair using an explicit slice of the remaining program
  and public observation provenance. A separate interface must enumerate the
  source bindings/statement edits it permits and log every actual change.
- Learn when that repair improves complete execution under a specified later
  recovery policy and shared remaining budget. Evaluate the compiled controller
  on fresh full episodes, because changing the policy also changes reached
  states and later intervention values.

The current policy-relative study tests part of the second component with
unchanged bodies. It does not implement the first component or establish their
joint contribution.

## Small mechanism study before expansion

Build and freeze a separate mid-execution disturbance adapter, initially for
the three exposed PSM training programs. Target displacement after an observed
approach is the first candidate; slip and receiving-region displacement are
later candidates, not implemented capabilities. Freeze trigger semantics,
physical bounds and applicability before any outcome-based tuning. Record
scheduled, applied and physically effective disturbances separately. Keep
nonapplied and ineffective cases in the scheduled denominator and report the
verified-injection subset separately.

All controllers must have equal allowed observations, editable program scope,
physical horizon and model-call ceilings. Every extra query, failed search,
repair execution and model call counts. An interface expansion cannot be given
only to the proposed method. Preserve the old source/step budget for the
unchanged baseline and explicitly label expanded-interface adaptations.

Required comparisons within the expanded interface:

| Comparator | Mechanism being separated |
|---|---|
| Original and simple continuation | Whether any added mechanism is needed |
| Fixed library plus learned selection | Whether new code adds useful behavior |
| Geometry-based target/segment translation | Whether ordinary spatial correction suffices |
| Refresh state-derived bindings at every eligible boundary | Whether generic re-observation/recomputation suffices |
| Feedback-driven whole-program revision | Whether localized program dependencies beat generic code repair |
| Dependency-guided repair preserving the remaining plan | Whether learning transferable executable repairs adds value over graph-based plan repair |
| Random candidate selection under the same budgets | Whether search guidance adds value |
| New code with geometry only / geometry plus program context | Incremental value of the remaining program |
| Identical code with single-intervention / policy-relative labels | Value of learning with the actual continuation |

Observation provenance and variable names must not become task/seed dispatch.
Test alpha-renaming and held-out source programs. Training may use native final
outcomes, but deployed predicates may not inspect evaluator success, fault IDs,
hidden object state or scene seeds. A useful generated repair must actually run;
replacing it with the fixed fallback on paired cases is needed to attribute
its contribution. A co-occurring execution alone is insufficient.

Continue only after complete-episode gains over the strongest fixed/refresh
controls, or comparable success at materially lower total cost, repeat across
independent generation searches and transfer to unseen programs. Existing
interrupted-search records remain disclosed and cannot be relabelled three
clean independent repetitions. Keep the separate ten-task by ten-scene normal
benchmark and second environment for later validation, with disturbance results
reported separately.

## Prior-art boundaries checked against primary sources

- [ASPIRE](https://research.nvidia.com/labs/gear/aspire/) already uses execution
  traces, program revision, evolutionary search and reusable skills. These
  ingredients are comparators, not our novelty claim.
- [EmbodiedRSI v2](https://arxiv.org/html/2610.10498v2) compares code, skill and
  joint hypotheses from common initial states and selects experiments by
  information value and cost. Joint changes and paired execution are not new.
- [DiMuRe](https://arxiv.org/html/2611.04226v1), sections IV-C and IV-D, already
  adapts recorded grasp segments by geometric translation, updates placement
  targets and checks recovery preconditions. Object displacement plus translated
  waypoints is therefore a necessary baseline, not a differentiating result.
- [CoRe](https://arxiv.org/abs/2608.14822) uses an imagined frozen-policy
  continuation to realign the robot and scene. Returning control to a viable
  continuation is already an established recovery objective.
- [LOGIV v3](https://arxiv.org/html/2610.40016v3), section III-C and appendix A-B,
  explicitly traces failed support dependencies, retains unfinished operators,
  derives repair conditions backward through the retained plan, and validates
  repair plus continuation under a symbolic model. It has no trainable
  components. Thus dependency-guided local repair preserving the remainder is
  directly overlapping prior art, not a new framing we can claim.
- [RoboRepair](https://arxiv.org/html/2410.18893v1) already generates recovery
  programs from execution traces to avoid repeating completed actions.
- [DynaFix](https://arxiv.org/abs/2512.24635), in software program repair, uses
  updated variable states, control-flow paths and call stacks in iterative
  patch generation. Adding variable-level runtime context alone is not new.

This follow-up search narrows the hypothesis further. The possible distinction
is learning reusable executable repairs and their applicability from physical
effects, including explicit numerical source-binding changes when needed,
without task-specific symbolic operator models. Test transfer to unseen source
programs under the same observation and edit access, and charge the offline
discovery cost. LOGIV's symbolic validation and our empirical paired outcomes
are different evidence, not interchangeable guarantees. A graph baseline must
receive an explicit, documented adaptation and access budget; it cannot be
weakened by silently withholding the program context given to our method.

If generic refresh or graph-guided repair already explains the benefit, report
that result and revise the learning mechanism. Neither this feasibility note
nor the static inventory establishes novelty, empirical benefit or a safety
guarantee. Merely adding a learned selector to a dependency graph is insufficient.
