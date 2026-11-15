# Fixed-layout recovery checkpoint coverage

This development diagnostic follows the three targeted omitted-checkpoint
experiments. It covers every development case of the historical winner, without
selecting cases by success. It does not change the frozen fixed-pool or
independent-search studies.

## Question and scope

Does the historical two-point sampler omit beneficial or harmful interventions
at other reachable checkpoints of the **same compiled winner**? This study
exhausts that existing layout, not every possible source-code boundary, states
reachable only after earlier repairs, or arbitrary recovery programs.

The source is `adaptive-monitor-factorial-v1-20261112`, candidate
`random_search/bounded_completion_release_first`. Use all nine original warm
development cases: three source programs, scene 1300, three perturbation
conditions. These are three task/initial-scene clusters with exposed outcomes.
They are not independent new scenes or a generalization test.

## Plan frozen before new execution

Reuse the audited unmonitored controls and their exact compiled programs. Verify
their result receipts, evidence digests, program digests and complete source
study audit. Inventory every emitted checkpoint, including unavailable ones.
For each checkpoint with `allowed=true` and positive remaining budget, schedule
one `check` and one forced `repair` episode. Also schedule `refresh` where the
native two-arm feature permits it. Unlike the historical selector, do not
discard points solely because fewer than six physical steps remain.

Each episode reexecutes the full program from the same initial seed and
perturbation. Intervene once at the specified checkpoint; continue without
intervention at all other checkpoints. Run the entire remaining source program
under the original shared 50-step limit. There is no snapshot reset, model
request, automatic retry, or new outcome-dependent probe selection.

The manifest binds the complete plan, old selected points, all reused control
evidence, implementation and this protocol. Its exact rollout budget equals the
number of planned point/action pairs; model-call budget is zero. Publish it
before dispatch. Execute with at most two workers and charge every attempt,
including invalid executions. Repeated controls and the earlier three probes
remain separately costed historical evidence; do not count them as free new
executions. The exhaustive new bank pays again for any overlapping probes.

## Required audit and report

Verify every planned job, program, seed, perturbation, probe policy, immutable
claim, settlement and native dispatch. Check identical pre-intervention
checkpoint state and exact physical-action prefix against the reused control.
Recompute whole-continuation utility and retain every exclusion or failure.
Report gains, regressions, positive/zero/negative utility, physical steps and
queries by intervention action and membership in the old sampler, with
low-budget points separately identified. Preserve per-case labels and costs.

The complete bank is a coverage diagnostic. Comparing the full bank with the
old subset is **not an equal-cost selector comparison**. No learned deployment
policy is selected or evaluated here, and no post-hoc oracle outcome is deployed.
Future sample-efficient selection and joint code/applicability studies require
their own budget-matched protocols and withheld programs/scenes.
