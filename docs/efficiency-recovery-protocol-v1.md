# Efficiency and recovery campaign, 2026-11-12

Status: development screening and cross-source evaluation. This reopens research after the previous
phase closeout. The published native/paired/offline/repair results remain frozen.
The objective is to investigate all ten mechanisms, combine complementary ones,
independently confirm the resulting algorithm, and update the paper and GitHub
with measured evidence. A successful pilot does not complete this objective.

## Requirements and evidence

| ID | Mechanism | Required comparisons | State |
|---|---|---|---|
| 1 | Trace-guided motion optimization | P0, parameter search, trace-guided synthesis | 288/288 generated-program executions audited; profile replicates 30/36 and 34/36 vs parameter-only 36/36 |
| 2 | Phase/progress anomaly detection | boolean flags, phase/progress checks | 144-episode checkpoint/monitor ablation and 24 speed-plus-flags controls audited; speed plus either flags or successor checks reaches 24/24 |
| 3 | Cost-aware continue/recover/replan | online, periodic, simple trigger, adaptive arbitration; budget curves | complete 84-episode grid audited; local-only and hybrid both 6/6, hybrid never calls the model; separate 40-call native reference 4/6 with 31 actual calls |
| 4 | Local recovery library | handwritten retry, fresh generation, retrieved recovery; construction cost | 12 generated helpers and 18 checkpoint executions audited; six autonomous-runtime parity cases pass; 72 full-program comparisons running, with an additional 18-scene explicit-contract fresh control declared |
| 5 | Adaptive code block length | fixed short, fixed long, adaptive; identical observation permissions | 108 initial executions and guarded checkpoint ablations audited; guarded speed flags preserve 24/24 while reducing state queries from 897 to 569 versus short blocks |
| 6 | Contrastive feedback compression | tail, uniform, outcome-aware, success/failure contrast; matched byte cap and measured tokens | 84/84 executions audited; contrast has no incremental benefit in this pilot |
| 7 | Variation-aware synthesis | ordinary, generic robustness, explicit variation specification | full matrix audited: generic 34/36 in both replicates; specified range 31/36 and 34/36; no demonstrated range-specific advantage |
| 8 | Separate structure/parameter optimization | parameters only, code only, joint | all 144 joint executions audited; no joint arm beats parameter-only 1.30 reliability, 36/36 |
| 9 | Candidate diversity and test allocation | single best, uniform, random, adaptive testing; total search cost | 219 frozen-policy replays complete; no incremental benefit over uniform eight-query selection on this development probe |
| 10 | Local counterfactual diagnostics | full rerun vs validated prefix/state replay; replay-equivalence gate | 4 smoke + 24 stress executions audited; verified fresh-prefix diagnostics, no snapshot speedup claim |

Final deliverables also require a selected algorithm, A/B/A+B factorial
comparison, repeated generations, provenance-audited independent confirmation,
all-ten-task assessment, auditable aggregate costs, updated manuscript and
reproducible code/results pushed to Glaz-j/pyrua-surrol. Negative results remain
in the record. Do not label an untested combination a contribution.

The [all-task development protocol](deployment-development-protocol-v1.md) now
extends the screened mechanisms to three complete source-program cohorts. All
30 native parity cases pass; the predeclared 150 normal-condition plus 90
perturbation comparisons are complete and audited. P0 reaches 28/30 normal
task/cohort cases and 13/18 stress cases; both combined arms reach 30/30 and
18/18 respectively. This remains development work before
algorithm selection and independent confirmation. The manuscript's related
work is updated to 23 references, while its numerical claims still describe the
completed first phase until the new campaign can be reported coherently.

The parameter-only 1.30 multiplier completes 36/36 development cases, compared
with P0's 33/36. Across the 33 common successes it uses 13.06% fewer environment
steps, while summed tip path is 0.15% longer. This is a strong zero-inference
baseline, not evidence that the proposed runtime mechanism is novel or better.
The [runtime protocol](adaptive-runtime-protocol-v1.md) documents its separate
parity gates, heuristics and incomplete periodic-scheduling comparison.
The [stress/factorial protocol](stress-factorial-protocol-v1.md) freezes stronger
conditions and the first speed-plus-recovery combination, retaining all expert
and policy failures. It does not upgrade development cases to confirmation data.

The completed 96-episode factorial extends 24 paired baseline scenes: P0 17/24,
flag retries 19/24, progress retries 21/24, speed 22/24, speed plus progress 22/24.
On 17 common successes, speed and fusion both use 554 steps versus P0's 631
(12.20% fewer), with summed tip path 0.62% longer. Fusion adds four interventions
without an additional success. This direct combination has no demonstrated
incremental benefit; it is not the selected final algorithm.

## Completed synthesis screen

The completed joint screen retains both profile-generation replicates. At factor
1.15 their joint success counts are 32/36 and 33/36; at 1.30 they are 33/36 and
34/36. The unchanged profile parents score 30/36 and 34/36. Joint optimization
reduces steps on common successes, but does not improve on the simple 1.30 P0
parameter baseline's 36/36 reliability. See `joint-factorial-paired.json` for
each four-arm shared-success denominator and all pairwise regressions.

The stronger contact-checkpoint screen is also complete. P0 scores 17/24;
speed alone 22/24; successor-aware guarded recovery 22/24; their combination
24/24. However, the necessary speed-plus-simple-flags control also scores 24/24.
Successor checks use 12 local continuations versus 17 for flags, and 557 versus
558 steps on the 17 P0-common successes. These are small development efficiency
differences, not a demonstrated reliability advantage for the more complex
monitor. Guarded versus short flag checkpoints preserve 22/24 success while
reducing public-state queries from 898 to 570. The completed speed-plus-short-flags
control also reaches 24/24 with equal common-success steps; guarded speed flags
reduce queries from 897 to 569. Independent confirmation, repeated source programs and all-task
assessment remain required; the selected final algorithm is not yet frozen.

The [autonomous library protocol](autonomous-recovery-library-protocol-v1.md)
extends checkpoint-conditioned helpers to live alarm detection and resumption
of the original Python program. A separate explicit-checker-contract control
addresses prompt-information asymmetry in the first fresh-helper arm; all
original attempts remain counted. The [campaign cost ledger](campaign-cost-accounting-v1.md)
now inventories actual attempts, deduplicates nested provider records, and keeps
unknown usage separate from zero. Its current snapshots are incomplete while
development and confirmation work remains.

All 24 generated programs were evaluated on all twelve per-task development
cases, for 288 audited episodes. Report each independent generation separately:

| Synthesis arm | Replicate 0 | Replicate 1 |
|---|---:|---:|
| Independent rewrite | 30/36 | 30/36 |
| Trace-profile rewrite | 30/36 | 34/36 |
| Generic robustness prompt | 34/36 | 34/36 |
| Explicit variation specification | 31/36 | 34/36 |

P0 completes 33/36 and the simple 1.30 parameter baseline completes 36/36. Every
generated candidate completes all twelve NeedlePick and all twelve PegTransfer
cases, but some regress on BiPegTransfer. This supports retaining the original
program as a strong reference instead of assuming a full rewrite is better.
Common-success motion reductions are reported separately for each arm in
`generated-paired.json`; the paired-success denominators differ and must not be
used as a like-for-like ranking of speed. Construction costs remain 24 model
attempts and 451,122 total tokens, plus all 288 evaluations.

## Calibration before mechanism selection

Three tasks: NeedlePick, PegTransfer, BiPegTransfer. Seeds 0, 1, 2, 3 are known
development scenes, never a held-out set. Cross each with three conditions:

* `clean`: unchanged native environment.
* `position`: translate initial manipulation geometry +2 mm along world x.
  For needle pick translate the needle and goal. For peg tasks translate the
  peg board, all blocks and goal together, preserving their relative placement.
  Robot bases/workspace bounds remain fixed. Recompute expert waypoints before
  either policy executes, and refresh observations. No uncounted simulation
  actions are used. This is an initial geometry shift, not perception noise.
* `attenuation`: multiply translational action channels by 0.5 for environment
  steps 6 through 11 inclusive (zero-based action indices); preserve rotational
  and gripper channels. Schedule depends on environment step, never policy ID.

Run P0 and the native expert on the same 36 cases. Expert failure is diagnostic,
not a proof of impossibility and not a reason to selectively remove a case.
Inspect calibration before freezing a screening manifest. Any revised condition
gets a new version and retains all earlier evidence. Public policies receive
only existing exact-state APIs and task knowledge. Expert internal waypoints,
scenario IDs, seeds and host action traces are not policy context.

The new executor reuses the native ArmToolkit and run_openai_agent for recorded
P0 or validated candidate responses. All new interventions live in the separate
`repro/efficiency` package. Original responses remain byte-identified and ordered.
Before comparison, clean P0 outcomes, action sequences and initial fingerprints
must match the existing executor on identical scenes. Per-episode process
watchdogs remain mandatory. Unfinished attempts are retained, not retried blindly.

## Metrics and decision rules

Record backend success, consumed environment steps, summed per-arm tip path
length (world units and metres), end-to-end/execution/model times, model calls,
provider input/output/cached tokens, candidate-generation and selection costs.
Record failure outcomes too. Compare motion efficiency on paired successes and
report total success counts alongside it; early failure is not a speedup.
ActiveTrack's fixed 500-step survival horizon is not an optimization target.
Actual currency cost remains unknown without a billing source.

First screen individual mechanisms, then freeze the two complementary candidates
for P0/A/B/A+B. Treat screening scenes as development. Freeze independent cases
before execution after auditing historical seed exposure; repeat generation for
finalists. Count every failed/invalid generation and all simulator evaluations.
Use matched generation/feedback/evaluation budget controls. A remaining-step
heuristic and outcome-aware trace compression are established strong baselines,
not new contributions. Do not revive AST feedback selection without new evidence.

## First screening round (frozen before new model requests)

Four synthesis arms, two independent generations per task (24 total):
`independent`, `profile`, `generic_robust`, `specified_robust`. All start from the
same complete original P0 sequence, native API/knowledge and efficiency objective.
The latter three share identical public calibration profiles, sampled uniformly
as whole cases if necessary to fit 16,000 UTF-8 bytes. No expert actions, seeds,
condition labels, host traces or case names enter that profile. The specified arm
also receives the declared variation specification. Prompt lengths are not
matched in this exploratory comparison; report actual input/cache/output tokens
and add length controls if this mechanism survives screening.

Each generation uses `gpt-6-astra`, high reasoning and 8192 maximum output tokens,
the existing exact submit-candidate contract/static checker, one HTTP attempt,
no output repair, and a 930-second outer process watchdog. Preserve all invalid
outputs and costs. Method order rotates across tasks and generation replicates.
This is not a reproduction of any external paper's complete algorithm.

A parameter-only reference has two predeclared movement-speed multipliers per
task (1.15 and 1.30), capped at the native maximum step displacement. Original
waypoints, cell order, gripper actions and horizons are preserved. Its six
candidates require zero model calls. This tests a limited numerical search; full
joint code/parameter optimization remains pending.

Every valid candidate is evaluated on all twelve task-matched development cases.
With all generations valid, this means 288 synthesis-candidate evaluations plus
72 parameter-candidate evaluations. Report each replicate, not an oracle choice
of the best candidate per test scene. Candidate selection happens only after
this development round; no independent confirmation cases have been opened.

Entry points: `scripts/efficiency_candidates.py`,
`scripts/efficiency_parameters.py`, `scripts/evaluate_efficiency_candidates.py`,
and `scripts/report_efficiency_suite.py`. Prepared manifests are immutable;
resuming never replaces a partially recorded attempt.

## Literature anchors

* React When You Need To: https://arxiv.org/abs/2609.22587 (VLA inference scheduling).
* PyRUA-REAL: https://arxiv.org/abs/2611.06768 (memory, skills, offline deployment).
* ASPIRE: https://arxiv.org/abs/2607.00272 (feedback, repair, program libraries).
* RoboRSI: https://arxiv.org/abs/2610.12424 (hierarchical scoped skill revision).
* AdaRSI: https://arxiv.org/abs/2610.20474 (diagnosis and selective adaptation).
* ECO: https://www.usenix.org/conference/osdi26/presentation/lin-hannah
  (software profiling/validation inspiration, not a robot baseline).
* PerfCoder: https://aclanthology.org/2026.findings-acl.675/
  (runtime-aware code optimization; prompting alone is not its reproduction).
