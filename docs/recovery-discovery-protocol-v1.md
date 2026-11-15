# Recovery discovery: fixed-winner mechanism protocol v1

This first experiment explains the historical `bounded_completion_release_first`
candidate selected by random acquisition. It is not a newly learned algorithm.
The historical study completed 210/220 with this candidate and 160/220 with
original source programs. Action edits, recovery code and checkpoint placement
all changed together; the historical comparison does not isolate their effects.

## Frozen variants

All variants use the same native PyRUA/SurRoL executor, initial scenes, physical
perturbations, task horizons and original source programs. No model is called.
The candidate comes verbatim from the prior evaluation plan, with explicit
field-level changes in `repro/recovery_discovery/ablation.py`.

| Arm | Action edits | Monitor and repair | Additional checkpoints |
|---|---|---|---|
| original | None | None | None |
| instrumented_original | None | Disabled | None |
| actions_only | Winner | Disabled | None |
| recovery_only | None | Winner | Winner |
| full | Winner | Winner | Winner |
| simple | None | Unmet-target continuation | Winner |
| actions_simple | Winner | Unmet-target continuation | Winner |
| full_simple_body | Winner | Winner monitor, simple repair body | Winner |
| full_original_layout | Winner | Winner | None |
| full_uniform_layout | Winner | Winner | Earliest legal cuts, same maximum count |

The disabled instrumented arm checks whether wrappers/checkpoint reporting alter
physical execution or state-query costs. Original cell endings remain in all
instrumented arms. Uniform placement has the same **maximum**, not necessarily
the same realized cut count; realized cuts are reported per source program.
ECM tasks retain the original program in every arm, as in the historical study.

Simple continuation preserves the last move's target, arm, gripper, orientation,
tolerance and step size; it spends at most min(6, remaining native steps) per
call, with the existing maximum of two repairs. It is deliberately a simple
baseline, not a claim of optimal continuation. The single-body replacement
isolates this repair from the winner's monitor. Native terminal/horizon bounds
remain authoritative. No reset or rollback occurs within an execution.

## Cohorts and order

1. Correctness pilot: three historical training-source programs, new scene seeds
   1700, 1701, 1702, clean and strong conditions: 18 cases per arm, **180 native
   attempts**, zero model attempts. These are development observations.
2. Historical reproduction: unchanged 220 historical evaluation cases per arm,
   **2,200 native attempts**, zero model attempts. This is exposed reproduction
   data, not fresh confirmation. The original/full executable responses must
   match the historical originals before execution. Afterwards compare success,
   steps, queries, action bytes and final-state bytes against prior executions.

Each cohort has its own sealed manifest, precompiled applications, input hashes,
immutable cost ledger and exclusive episode directories. Publish its manifest
before execution. Two native worker processes run independent episodes. Invalid
attempts consume budget and stay in the denominator; preserve all failures.
If an infrastructure defect requires a protocol change, retain the old evidence
and create a new version rather than overwriting or silently retrying it.

Root-manifest seed inventories check explicit historical case seeds. They do
not establish absence of every possible prior exposure. Historical task and
source-program exposure is explicit. No final-test seed bank is frozen here.

## Measurements and decisions

Report completion per arm, task and condition; physical steps, state queries,
actual repair calls/steps, unknown monitor outputs and invalid evidence. Compare
paired gains and regressions, retaining invalid pairs separately. The unit is
the whole episode with unchanged initial state, not an individual intervention.
A zero-step repair is not inherently wrong; stopping may be appropriate.

Primary mechanism contrasts: original vs actions_only; instrumented_original vs
actions_only; actions_only vs full; recovery_only vs full; simple vs recovery_only;
actions_simple vs full; full_simple_body vs full; both layout controls vs full.
Exact physical parity of instrumented_original and original is checked before
interpreting action-only differences. Inspect costs separately even if physical
trajectories match. Report negative and mixed effects without selecting a new
winner on these exposed cases.

Proceed from the pilot only if native evidence is valid, compiled variants match
the plan, pairing is correct and no unexplained instrumentation discrepancy is
present. Outcome improvement is not a pilot eligibility requirement. Historical
replication mismatches must be diagnosed before claiming 210/220 reproduced.

## Full research scope after this experiment

The roadmap remains: (1) mechanisms, (2) three independent searches, conditionally
ten, (3) effect-driven multi-step recovery synthesis jointly with learned
applicability and cross-program/task transfer, and (4) fresh ten-task by ten-scene
normal evaluation with separate disturbances, then a second environment if the
stability/transfer gates pass. This protocol does not declare those stages done.

Search repetition and scene seeds will be separate experimental axes. First use
a common fixed candidate pool to isolate random versus active acquisition; then
compare complete generation-feedback loops. Include no-feedback resampling,
static guidance and mismatched-feedback controls, and retain all attempts and
mean/spread/worst-case costs. Exact budgets and splits require a separate frozen
search protocol before model execution. Do not repeatedly tune on final tests.

The advancement gate is stable superiority over random search and simple recovery
at a common budget ceiling, or materially lower discovery cost at comparable
success, together with cross-program transfer. A negative mechanism result calls
for changing the hypothesis rather than adding modules or launching a large
confirmation campaign. Existing winner construction costs remain reported once
as shared historical costs; zero-model ablation does not mean free discovery.
