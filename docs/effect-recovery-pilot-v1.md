# Execution-effect recovery: research direction and development pilot

Declared 2026-11-12 before this pilot's first simulator episode. This is a new
development study; previous frozen runtime, results and preprint stay unchanged.

## Research question

Can a PyRUA executor interrupt an ineffective grasp before spending the whole
lift budget, repair the responsible interaction from current public geometry,
and resume the original goal? A reached tool position does not establish that
an object was picked up. Conversely, `holding=False` immediately after closing
is not failure in SurRoL: attachment is created after lifting.

The intended longer-term method connects program intent, observed effects,
repair applicability and a validated reusable patch. The current implementation
is a small handwritten feasibility prototype, not that complete algorithm.
It does not establish novelty or reproduce the external systems below.

## Primary literature inspected on 2026-11-12

| Method | Relevant mechanism | Adaptation to investigate |
|---|---|---|
| [RoboRSI, October 2026](https://arxiv.org/html/2610.12424v1) | Skill responsibilities and input/output contracts localize revision | Repair the grasp-producing fragment rather than regenerate the full remaining program |
| [RoboDoctor, October 2026](https://arxiv.org/html/2610.35604v1) | Distinguish failed motion from failed physical effect; verify operations and re-ground reusable experience | Measure object following during lift; preserve useful state and recompute repair targets |
| [ASPIRE, 2026](https://research.nvidia.com/labs/gear/aspire/) | Detailed traces support diagnosis, repair validation and reusable skills | Store repair applicability and outcomes, including negative outcomes, before library reuse |
| [Code-as-Monitor, CVPR 2025](https://openaccess.thecvf.com/content/CVPR2025/html/Zhou_Code-as-Monitor_Constraint-aware_Visual_Programming_for_Reactive_and_Proactive_Robotic_Failure_CVPR_2025_paper.html) | Executable constraint monitoring for proactive/reactive failure detection | Compile inexpensive checks at code execution boundaries; this pilot uses public exact state, not their visual representation |
| [VASO, June 2026](https://arxiv.org/abs/2606.05395) | Contract verification and counterexample-guided revision | Distinguish sampled execution evidence from formal guarantees; this pilot makes no formal verification claim |
| [CaP-X, 2026](https://arxiv.org/abs/2603.22435) | Separates abstraction, interaction and grounding in code-policy evaluation | Keep the native primitives and observations fixed and measure executor changes separately |

RoboDoctor's archived stage comparisons involve outcome selection and unmatched
reference budgets; they motivate a mechanism, not an effect-size prediction.
Our earlier screens already found that richer monitoring and generated recovery
libraries need not outperform simple controls. A new complex method must beat
those controls on the same scenes and physical horizon.

## First implementation

An instance-local middleware wraps the public `move_to` and `set_gripper`
methods while preserving the native toolkit, persistent Python namespace,
primitive ledger and simulator success predicate. It can act within a Python
cell. No environment reset, simulator rollback or host-only state is available
to the decision rule. The pilot reuses the recorded source-zero program; it
does not yet test new online Astra generation with this middleware.

After an explicit single-arm close, a requested upward closed-gripper motion
is split after at most two physical steps. If the tool rises at least 4 mm but
the object's vertical displacement is below one quarter of that rise, with no
attachment or terminal success, the effect is classified as missing. Without
motion evidence or with an object already following, no repair is inferred.

One regrasp per episode is allowed: open for one step, approach the current
public grasp point using a 3 mm displacement cap, close for four steps, and
resume the original lift target at no faster than the native 4 mm cap. The
extra regrasp is capped at ten physical steps and must reserve the original
remaining lift allowance plus two tail steps. These are heuristic settings,
not learned values. Existing bounded continuation remains enabled; its local
cap is unchanged, so total local correction allowance is larger for the new
arm, while every method retains the same overall 50-step task horizon.

This prototype does not infer arbitrary Python intent, dual-arm handoffs, or
camera recovery. Repair success and whole-task success are reported separately.
An attempted repair is never counted as successful just because code ran.

## Pilot matrix fixed before execution

- Source group: 0, the original preserved source bundle.
- Tasks: GauzeRetrieve, NeedlePick, PegTransfer.
- Scene seeds: 0, 1, 2, all development-exposed.
- Condition: normal, without added perturbation.
- Arms: original (`p0`), bounded continuation (`recover`), speed plus
  continuation (`fusion`), speed plus continuation with a closed-motion native
  speed cap (`contact_slow`), effect recovery at native speed (`effect`), and
  effect recovery with parameterized motion (`effect_fast`).
- Total: 3 tasks × 3 seeds × 6 arms = 54 episodes, nine per arm.
- Model requests: zero in this first mechanism test. Historical construction
  of the source program is not free and remains in its original ledger.
- Every episode has the original 50 physical steps, a fresh process, a
  150-second outer watchdog and exclusive evidence paths. Three workers.

The `contact_slow` control tests whether a benefit is merely explained by
slowing closed-gripper movement. All successes and regressions are retained.
Per-task counts, paired gains/losses, physical steps, queries, repair attempts
and extra steps are reported. Conditional motion comparisons use only shared
successful cases. This selected nine-scene pilot is neither the 100-scene
benchmark nor an independent test, and it cannot establish significance.

## Decision after this pilot

If the new mechanism only matches `contact_slow`, retain the simpler explanation
and do not promote the complex method as a contribution. If effect diagnosis
finds actionable failures but repair fails, inspect applicability and contact
geometry before adding more model calls. A later model-generated patch should
include an entry condition, expected effect, budget, continuation point and
failure outcome, then pass development validation before reuse. Freeze the
resulting method before opening fresh evaluation seeds or expanding to ten
source groups. Extension of original coverage and new-method evaluation remain
separate studies.

## Separately declared known-failure diagnostic

After reviewing historical seed-1000 traces and the first pilot's partial
results, an additional panel was declared: the same three tasks and six arms,
all at seed 1000 (18 new executions). Its manifest is
`runs/effect-recovery-diagnostic-v1-20261112/manifest.json`. It uses the exact
same middleware and budgets, with no tuning after pilot execution began.
The original seed-1000 GauzeRetrieve speed/fusion failure motivates this
panel; all three tasks and all controls remain included. This intentionally
selected, already exposed panel tests whether the repair branch works and is
reported separately, not pooled into the pilot or labeled a fresh test.
