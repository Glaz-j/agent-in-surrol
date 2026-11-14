# Three program-learning studies on PyRUA

User authorization: attempt **all three** proposed A+B methods. This workplan
keeps that scope; infrastructure, unit tests, or one successful repair do not
constitute completion. The existing effect-recovery study stays frozen.

November 15 update: all three proposed methods have been implemented and
tested in the bounded native experiments described below. The adaptive-monitor
main study, skill factorial V3/V4/V5 and continual V2/V3/V4 have passing complete
audits and final analyses. See the [audited findings](program-learning-results-20261115.md).
All main-study raw evidence is committed, including the final continual V4
records in `eedf5d68a`. The attempted joint algorithms do not outperform the
strongest simple controls; successful new contributions are not claimed.

The subsequent [33-root cost index](../results/program-learning-costs-v1-20261113/campaign-cost-index-002.md)
and [mechanism coverage review](program-learning-mechanism-audit-20261115.md)
are now available. They retain unknown usage and identify unsupported benefit
claims. The [final reconciliation](../results/program-learning-costs-v1-20261113/complete-main-cost-binding-001.md)
binds the nine complete main/API audits to the unchanged cost ledger.

The [historical source-bank costs](../results/program-learning-costs-v1-20261113/historical-source-costs-001.md)
add a separately authenticated account of 30 original code-policy episodes
and 1,351,230 recorded tokens, counted once across downstream reuse. The
33-root campaign totals retain their original scope. Full continual V2 raw
evidence and its 27-checkpoint rejection explanation are published in
`64a921b40`. Factorial V4 has passed its complete audit; its full raw
evidence is published in `1ba5b93f2`. Factorial V5 has also passed its
complete audit, with full raw evidence in `2c1206bea`. Continual V3 has passed
its complete audit, with full raw evidence in `2d3239666`. Continual V4 has also
passed its complete audit, with full raw evidence in `eedf5d68a`. All 27 V4
checkpoints retain the original plan; the [rejection reconstruction](../results/skill-group-continual-v4-20261113/rejection-explanation-001.md)
distinguishes 25 unsuccessful development selections from two higher-cost
calibration rejections. The original requirements below remain the reference
for interpreting these negative results and the documented implementation limits.

## Research requirements and completion evidence

| Study | A: required mechanism | B: required mechanism | Evidence required before closing the study |
|---|---|---|---|
| diagnosis | Executable competing hypotheses; cost-sensitive active intervention selection; paired full-program trials; noisy-evidence posterior updates and stopping | Induce executable, role-parameterized AST repair operators from verified before/after programs; applicability guards; mutation, merging, selection, and reuse | Real intervention decisions and outcomes; operator transfer to learner-held-out tasks/programs; matched-budget controls and negative results |
| monitor | Evolve executable program/monitor pairs using physically realizable counterexamples, independent outcomes, false-negative and unnecessary-intervention evidence | Fit observation/repair/model-call value estimates from development interventions; calibrate risk on separate data; decide under remaining budgets | Real joint search and runtime decisions; failure-inclusive cost/quality curves; independent calibration and held-out outcomes |
| skills | Search split/merge/parameterization of skill boundaries from execution and repair dependencies; score reuse, locality, description length and validation cost | Learn observable applicability and competence of competing skill versions; route or abstain; retain reliable fallback | Real structural changes and version choices; sequential-task evaluation, old-task regressions, different task orders and transfer |

Every study must run baseline, A only, B only, independently fitted A+B
(stack), and jointly fitted A+B (joint). Study-specific controls must also
address the stated research questions: random interventions, single-trace
repair and text/code retrieval for diagnosis; fixed-rate monitoring,
fixed-threshold escalation and direct replanning for monitor; flat/fixed
hierarchies and single-version replacement for skills. Adaptations must be
named as adaptations, not reproductions of a whole external method.

Novelty remains a research hypothesis. Core source methods and closest overlap:

- [ASPIRE](https://arxiv.org/html/2607.00272v1): program-population search,
  per-primitive multimodal traces, reusable repair guidance.
- [RoboRSI](https://arxiv.org/html/2610.12424v1): scoped skill refinement,
  earliest failing node, interface responsibilities and affected-task replay.
- [Code-as-Monitor](https://arxiv.org/html/2412.04455v2): executable spatio-temporal
  monitors and compact geometric constraint elements.
- [ContraFix](https://arxiv.org/html/2605.17450v1): contrasting failing and
  non-failing executions, repair specifications and mutation-strategy memory.
- [LOGIV](https://arxiv.org/abs/2610.40016): dependency checking, local restoration
  and retained-continuation validation; these alone are not our novelty claim.
- [PyRUA-REAL](https://arxiv.org/abs/2611.06768), submitted November 4, 2026:
  physical exploration, persistent memory, executable skill reuse and deployment
  without an online agent. Method sections 3.1-3.4 were checked against our proposed
  mechanisms. Its researcher sets experiments and stopping criteria; its engineer
  tests implementations. Facts, memory and executable implementations persist,
  including applicability and limitations. Therefore experiment planning,
  feedback-driven revision, reusable skills and agent-free deployment are shared
  foundations, not sufficient novelty claims. Our narrower hypotheses concern
  cost-aware competing-intervention selection and executable repair operators;
  counterexample-driven joint program/monitor/placement search with learned runtime
  action values; and evidence-driven skill-boundary changes with conditional
  coexistence of incompatible versions. These are proposed distinctions to test,
  not a claim that the paper proves their absence from all prior work. Text/code
  retrieval controls here remain limited adaptations, not reproductions of its
  researcher-engineer workflow. Cross-task and development-cost comparisons must
  match observations, budgets and evaluation splits before claiming superiority.

## Shared implementation

1. Preserve PyRUA's native Python cells, sandbox, robot API, task horizon and
   backend success predicate. A new execution adapter accepts a versioned
   program artifact and re-executes its Python, including branches and queries.
2. Treat recorded actions as evidence, not a substitute for executing a
   modified program. No claim that a Bullet snapshot also restores Python state.
3. Represent code structure and observable effects without task-name or seed
   rules. Mark unsupported/opaque Python conservatively. Program analysis is
   not a proof of robot behavior or a complete Python effect system.
4. Keep generated candidate validation, proposal provenance, model responses,
   consumed/unknown usage, full rollout traces, process receipts and rejection
   outcomes. Model invalidity and task failure still consume their budget.
5. Give the learner only the declared code/public observations/feedback view.
   Privileged host state, scenario labels, seed identifiers, future outcomes
   and held-out results are not admissible features. Host-only diagnostics may
   verify paired initial states but cannot be supplied to the learner.
6. Reserve costs before execution; a crash or unknown model outcome never
   restores a used slot. Physical replays pay for the whole prefix and suffix.
   Shared data are charged once physically and disclosed as shared input to
   each method; method-specific search cannot borrow another arm's outcomes.

### Audit replay without new experiments

A [local-filesystem mirror validation](../results/program-learning-audit-mirror-v1-20261113/README.md)
reproduces the published first V4 continual prefix audit exactly from 3,698
hash-verified inputs. The unchanged auditor completed in 134.514 seconds after
a 65.181-second copy phase; discovery time and uncontrolled caches prevent a
controlled speedup claim. The earlier missing-requirements rejection is retained.
This provides a checked route for relocating read-only audit inputs, with zero
new model or native execution attempts. It does not replace any running study,
change its frozen source, or count as completion of a final audit.

### Cross-study ledger aggregation

The [budget inventory tool](../scripts/summarize_program_learning_budgets.py)
sums an explicit list of study ledgers, retaining failed requests, missing usage
and pending reservations. It checks sealed manifests, budget owners and limits,
canonical contiguous claims, receipt bindings and numerical costs. Repeated
paths are rejected; identical-content physical reruns in distinct studies are
counted separately. Two early pilot schemas have explicit compatibility rules.
Nine [targeted tests](../tests/test_program_learning_budget_inventory.py) cover
unknown and failed attempts, duplicate paths, real reruns, tampering, orphan
receipts, missing slots, manifest-budget drift and legacy pilots.

Run from the repository root, with a fresh output path:

```bash
python scripts/summarize_program_learning_budgets.py \
  --study runs/diagnosis-operator-factorial-v1-20261112 \
  --study runs/repair-transfer-controls-v2-20261112 \
  --out results/local-cost-inventory.json
```

Each output names every included study and claim. Historical generation and
prerequisites enter the total only when their own ledgers are selected; a shared
input reference does not add another charge. Pending reservations remain
distinct from settled attempts, and partial known sums retain unknown counts.
The inventory verifies ledger integrity; native outcomes and model usage still
require the corresponding study audits. It does not assert whole-project
coverage, equal per-arm spending, terminal completion or elapsed wall-clock
latency. The final campaign synthesis must explicitly include the relevant
completed, rejected and corrective studies and identify costs outside its scope.

The [first real-data inventory](../results/program-learning-costs-v1-20261113/completed-subset-001.json)
selects 15 completed studies explicitly. It contains 6,113 settled native
attempts, including 971 task failures, and 99 settled model requests, including
14 invalid proposals. Known model usage is 971,054 tokens with no unknown token
records in this subset; native receipts record 289,497 environment steps and
39,932 public-state queries. The [cross-check](../results/program-learning-costs-v1-20261113/completed-subset-001-crosscheck.json)
compares each study's counts and available token totals with its existing final
audit and verifies the exact committed ledger bytes.

This is an integration check on a declared completed subset. The seven live
studies, rejected bootstrap studies, other diagnostics and original source
construction are not all included here, so these numbers are not the final
three-study campaign total. The two early pilots use a different native-duration
field; the inventory retains those fields and their missing-value counts
separately instead of assuming identical timing semantics. No simulation or
model request is launched by this read-only aggregation.

The [closed-study cost index](../results/program-learning-costs-v1-20261113/closed-study-cost-index-001.json)
extends that integration check to 24 disjoint, closed research directories:

| Accounting component | Directories | Physical attempts | Model requests | Known tokens |
|---|---:|---:|---:|---:|
| Initial completed subset | 15 | 6,113 | 99 | 971,054 |
| [Additional terminal studies](../results/program-learning-costs-v1-20261113/terminal-supplement-001.json) | 6 | 370 | 7 | 113,405 |
| [Early split-budget and pre-ledger studies](../results/program-learning-costs-v1-20261113/legacy-supplement-002.json) | 3 | 73 | 3 | 71,696 |
| Closed-directory subtotal | 24 | 6,556 | 109 | 1,156,155 |

The terminal supplement includes both rejected skill initializations, the
boundary and counterexample experiments, runtime integration and its terminal
correction. The invalid original runtime execution remains charged alongside
the separately charged correction. A closed directory is therefore not the
same as a successful algorithm experiment.

The [legacy accounting adapter](../scripts/summarize_program_learning_legacy_costs.py)
checks the early pilot's shared-model and two arm ledgers against the exact
budget snapshots in its audited result. Failure-validation reuse adds no new
proposal charge. The 40 executor-parity attempts predate the budget ledger;
their existing audit and result/process digests bind their separate records,
without creating retrospective budget claims. Three additional targeted tests
check failed-attempt retention, rejection of resealed cost changes against the
audited snapshot, and rejection of pending historical claims.

The index verifies 946 additional published input files and records the seven
remaining studies with their frozen manifest hashes. Its 31-directory scope
consists of the 29 current top-level learning ledgers plus the two early special
layouts. The closed subtotal has no unknown token usage, but it excludes the
seven active studies and original source construction/prior efficiency research.
Final accounting must add the completed remaining studies and retain the
separate historical scope; this subtotal does not close the research objective.

## Staged execution without shrinking the objective

### Stage 0: executable foundation and parity

- Freeze a 40-attempt preflight: all 10 tasks x all 3 historical source programs
  at scene 1000 (30), plus a second source-0 execution for all 10 tasks (10).
- Compare each full-program replay against the previously audited clean P0
  baseline: exact initial fingerprints, actions, public primitive traces after
  removing measured durations, final states and outcomes. Duplicate source-0
  trials establish the proposed pairing mechanism on each task.
- Include full 500-step ActiveTrack survival. No method learning or model
  requests happen in this parity preflight. Its known scene is not a held-out
  evaluation of any new method.
- Validate AST dependency extraction, conservative unsupported cases,
  intervention acquisition/posterior math, split isolation and budget claims
  with adversarial tests before using those components in research.

### Stage 1: actual implementations and bounded development pilots

Implement and run every mechanism in the requirements table. Freeze per-study
split manifests, model/rollout caps, costs, controls and selection rules before
search, once the candidate interfaces are concrete. Use Astra via the existing
local proxy; expose and charge model calls instead of claiming the new search
is free because deployment can reuse a frozen program.

Run small pilots first, including single-arm, dual-arm and camera programs.
Each study must execute its learning loop and all four requested A/B variants;
a hand-selected successful patch or an offline table lookup does not replace
the requested algorithm. A negative pilot can justify no scale-up, not skipping
the other studies. Do not silently change goals to obtain a positive result.

### Stage 2: transfer, calibration and continual evaluation

Separate development, calibration/selection and held-out evaluation. Current
historical SurRoL tasks/results are exposed to the researchers; task holdout
from a new learner is not claimed to erase that exposure. Hold out task
families/program variants as well as scene seeds. Specify cross-environment
validation separately before claiming portability beyond this adapter.

The skills study additionally freezes multiple task orders and evaluates old
tasks after updates. Monitors use an independent task evaluator; proposal code
cannot redefine success. Calibration results report sample support and empirical
risk, not unproved safety guarantees. No mid-episode evaluation reset/rollback.

### Stage 3: comparison, audit and publication

Report the three studies separately with A/B/stack/joint outcomes and all costs.
Check whether joint design beats direct composition on learner-held-out data;
if not, report that the interaction claim is unsupported. Include negative
transfer, false alarms/missed failures, rejected candidates and unknown costs.
Publish code, frozen manifests, raw evidence and results to the existing GitHub
repository. Do not overwrite or retroactively rename previous paper results.

## November 13 snapshot (superseded by the November 15 status above)

The latest corrective studies are the [V5 skill factorial](skill-group-factorial-progress-v1.md)
and [V4 continual study](skill-group-continual-progress-v1.md), both using the
[fully audited reachability compiler](../results/skill-reachability-preflight-v1-20261113/final-audit.json).
V5 retains eight arms and 220 final cases per arm. Continual V4 retains three
arrival orders, three branches, 27 checkpoints with 160 cases each, and a shared
160-case original evaluation. Their full results remain pending. Earlier
variants remain immutable and retain their costs; reused development banks are
not fresh confirmation.

The [second V4 continual prefix](../results/skill-group-continual-v4-20261113/learning-prefix-audit-002.json)
now reconstructs four checkpoints (order 0 / joint stages 0–2 and fixed stage 0),
412 native executions with zero invalid executions, and four model requests
using 81,324 known tokens. Eight valid candidates preserve incumbent success
counts but increase runtime resource cost; all four checkpoints retain the
incumbent. One pending reservation is excluded. This supersedes the first
snapshot's coverage without adding its overlapping costs, and does not establish
held-out transfer or completion of the continual study. Detailed selection
counts and structure metrics are in the [continual progress report](skill-group-continual-progress-v1.md).

The [first V4 continual prefix](../results/skill-group-continual-v4-20261113/learning-prefix-audit-001.json)
reconstructs one checkpoint, 64 native executions and one 18,620-token request.
Both candidates complete 4/4 development cases but cost more than the original,
so no update is accepted. Its broader execution snapshot verifies 102 native
executions and two requests / 39,030 tokens, including unfinished-stage evidence.
The [first V5 execution snapshot](../results/skill-group-factorial-v5-20261113/execution-snapshot-001.json)
verifies 28 native executions and no new model requests. Neither snapshot is a
final learning or transfer result.

The [diagnosis factorial](../results/diagnosis-operator-factorial-v1-20261112/final-analysis.md)
and [whole-program repair/retrieval controls](../results/repair-transfer-controls-v2-20261112/final-analysis.md)
are complete; no additional benefit of active diagnosis or joint optimization
was found in this evaluation. The fixed-distribution monitor factorial is also
complete, without a joint advantage over its threshold control. Expanded
adaptive-monitor learning remains active; its 660 whole-program control
executions are already audited. Final comparison still requires the complete
adaptive-monitor and skill results, their learning-chain audits and all costs.

### Earlier protocol snapshots and development evidence

The following entries preserve the history of earlier protocols and pilots.
Version-specific statements about a then-current run are historical; the latest
corrective versions and remaining final work are listed above.

The acquisition diagnostic has [completed and passed full audit](../results/skill-probe-coverage-v1-20261113/final-audit.json):
192 native executions, zero new model calls, zero invalid executions. Guard-feasible
sampling produces 28/36 applied-body samples versus 4/48 temporal samples and
improves learned development completion from 8/12 to 10/12. The same fixed delivery
body already completes 10/12; learned routing saves eleven queries against it.
This is exposed-development evidence, not held-out superiority. The V4 full
factorial and V2 continual protocols use the revised acquisition rule; V3 remains
an immutable ongoing comparison. All full final results remain required.

The [sequential skill study](skill-group-continual-progress-v1.md) now has a frozen
executable protocol: three task-batch orders, learned/fixed boundaries and
single-version replacement controls, fresh old-task update screens, and 27 saved
checkpoints evaluated on 160 cases each. All checkpoints freeze before evaluation.
Its V2 protocol adds conservative guard-feasible acquisition after the exposed
development probes revealed zero version-body applications under the earlier
cap-one selector. The original V1 continual protocol remains unexecuted and
immutable. Full reconstruction and paired-analysis tools are now implemented;
physical execution and final audit remain required, not a completion claim.

The [150-execution group preflight](../results/skill-groups-preflight-v1-20261113/final-audit.json)
has now passed, including exact physical parity for all thirty programs. The
[new factorial protocol](skill-group-factorial-progress-v1.md) adds real Astra
structure/version search, separated A/B/stack/joint paths, matched atomic/fixed
controls and independent calibration, with 220 final cases per arm. Its outcomes
and full audits remain pending; sequential-task orders are still a separate
required study. The [660 expanded whole-program controls](../results/adaptive-monitor-controls-v1-20261112/report.md)
also completed and passed final audit; the adaptive monitor run remains active.

The first group-learning bootstrap was rejected by the native return-type checker
before any proposed skill body executed: 12 original executions and one Astra
request / 22,722 tokens are retained and terminal-audited. The current V2 protocol
adds public-method specialization while preserving the checker and the full
comparison. It starts a fresh bootstrap and retains V1 costs; see the progress
document for the reproduced compiler cause and differential checks.

### Inline skill groups with persistent local memory

The new `repro/skill_groups` representation removes the exact-expression matching
bottleneck without lifting source statements into functions. Each straight-line
group creates an explicit local context, and its public API calls receive whole
arguments bound to native parameter roles. Parameters retain their evaluation
order, return objects remain usable by the original source, and source assignments
before an exception remain visible. Loops and helpers create fresh contexts on
each entry; no global context stack or Python-state rollback is used.

Splitting and merging now changes actual behavior capacity: actions in one group
can share memory and one version choice; separate groups cannot. Versions are
generated Python action transducers with pure applicability guards and an
`original(values)` callback. Version selection uses sixteen public observation,
incoming-argument and structural features. Competence models are keyed by stable
version identifiers and interface scope, not exact code-template hashes. Models
require at least two scene clusters and abstain outside their observed support.
This expands admissible transfer; it does not demonstrate transfer benefit.

Eight tests verify argument order, native returns, partial writes at exceptions,
group memory isolation, meaningful split/merge behavior and query costs, reuse
across source spellings, scope/support fallback, and scene-cluster accounting.
The [150-attempt native preflight](../runs/skill-groups-preflight-v1-20261113/manifest.json)
covers all ten tasks and three original programs, with original, atomic, merged,
observed and stateful-identity arms. The identity body updates memory then calls
the original action; it is explicitly a validation fixture, not a learned fix.
All 120 compiled variants passed the native static checker before registration.
The first three programs are a stop-on-failure physical parity gate. This study
adds zero model requests and does not replace the full skill-learning factorial.

The separate `repro/skill_group_learning/proposal.py` interface lets Astra propose
two structures, each retaining two to four conditional versions. Existing version
contents cannot change under the same identifier; revisions need explicit parent
identifiers. Every version is compiled under its actual fixed-version policy on
every supplied compatible parent. Four additional tests check ancestry, duplicate
behavior, inadmissible group-hash lookup and coverage of native policy validation.
Real model search, paired competence fitting, A/B/stack/joint controls, multiple
continual task orders and old-task regression banks remain to be run.

### Full adaptive learning audit and matched-bank analysis

The new `scripts/report_adaptive_monitor_factorial.py` reconstructs both the
execution evidence and the learning chain: program/layout compilation, paid
intervention selection, paired-prefix equality, action-value samples, physical
counterexample acquisition, fitted models, proposal views, A/B separation,
candidate selection, stack fitting, independent calibration, and evaluation.
It also checks that each evaluation checkpoint includes every prior paid
attempt, including rejected model requests and failed physical trials. Terminal
reports bind all audited matrices by content hash. Its explicit `--prefix` mode
is limited to completed search records captured before the live execution
snapshot and cannot certify final results.

An initial local prefix audit verified 300 settled native executions, seven
model requests and 64,215 known tokens, with zero invalid executions. It rebuilt
the seed's 45 intervention samples and the first A candidate's 87 samples plus
nine actively selected paired trials; each candidate still had 5/9 development
successes. These samples occupy only three scene clusters, not 132 independent
scenes. This is intermediate development evidence, not held-out improvement.
Subsequent native work continues independently of the read-only auditor.

The companion `scripts/analyze_adaptive_monitor_factorial.py` requires complete
final audits for both the monitor factorial and the 660-run whole-program
extension. It checks matching parents and initial physical states, separates
clean/strong/novel results and ECM fallback, and reports per-task outcomes,
paired repairs/regressions, identical physical trajectories, and disjoint
development/calibration/evaluation costs. Historical control generation costs
are separate from new spending. Eight adversarial audit/analysis tests cover
foreign feedback, reused candidate identifiers, relabelled runtime policies,
hidden paid failures, unknown costs and matrices changed after an audit. The
final comparison has not yet run; both experiments are still in progress.

### Frozen whole-program controls for the expanded monitor bank

The [separate control extension](../runs/adaptive-monitor-controls-v1-20261112/manifest.json)
freezes all thirty already audited direct-generation, text-guidance and whole-code
retrieval programs from the completed repair-transfer study. Each arm executes
the exact same 220 cases as the expanded monitor factorial: ten tasks x ten
clean scenes, six manipulation tasks x ten strong-attenuation scenes, and six
manipulation tasks x ten novel-attenuation scenes. This adds 660 native attempts
and zero model requests. It does not revise either earlier frozen experiment.

These controls preserve their historical full programs for all ten tasks,
including ECM; monitor-learning arms instead declare original ECM fallback.
Original-source equality, task horizons, scene seeds and physical perturbation
parameters are checked explicitly. No new monitor outcome is read during
preparation or execution, and no outcome-dependent candidate selection occurs.
Historical model generation costs remain separate from new evaluation costs;
the earlier memory/search budgets are not assumed equal across methods. The
original arm will be reused for paired analysis once the monitor experiment
and its independent audit finish. Concurrent episode wall times are descriptive
because of contention; action, query and token counts are the primary costs.

Three tests check rejection of changed scenes/perturbations, source/parent/task
or horizon changes, and retention of invalid attempts and unknown costs. A
separate final auditor reconstructs jobs, action perturbations, native source
dispatch, complete ledgers and all thirty historical applications; it also
revalidates the historical control records without rerunning physics or models.
At protocol publication this extension has no new outcome evidence. It closes
the stronger-baseline gap after the earlier repair-transfer study showed that
simple retrieval could match the operator arm's four clean-case gains.

### Expanded adaptive monitor factorial

The [new frozen protocol](../runs/adaptive-monitor-factorial-v1-20261112/manifest.json)
integrates physical counterexample acquisition, learned checkpoint placement and
multi-action resource allocation in one experiment. It keeps independent A,
B-only, stack and joint comparisons, plus random counterexample search, fixed
checks, threshold checks, periodic checks and direct replanning. Two Astra
proposal rounds per search branch each produce two joint program/monitor/layout
candidates. A model views omit B's fitted models and learned-policy outcomes;
stack fitting occurs only after A selection. Joint first fits a warm allocator,
then acquires counterexamples under that same allocator, refits from new paired
probes and feeds its deployment results into subsequent proposals. Additional
warm learned-policy executions are paid so the search surrogate does not mix
outcomes from different runtime policies.

The development bank contains nine cases; independent calibration uses eighteen
cases across two seeds. Each final arm has **100 clean evaluations (ten tasks x
ten scenes), 60 strong-attenuation evaluations and 60 evaluations with a new
attenuation onset/duration/gain**, totalling 220. All source programs in evaluation
differ from the three training sources. Four camera tasks use explicitly declared
original-code fallback; monitor learning and novel perturbations apply to the six
PSM tasks. This is broader source/scenario transfer, not an ECM monitor algorithm.

The hard ceilings are 4,500 physical attempts and 1,100 model requests; the
enumerated schedule allows at most 4,234 and 1,044, respectively, with actual
consumption depending on reached checkpoints and selected runtime actions.
No automatic retries spend spare capacity. Acquisition cost includes steps,
queries, tokens and model request time in the same units as the selection
utility. Calibration requires no observed success regression and no increased
silent-failure count against fixed checks; unknown evidence cannot establish
eligibility. Eleven tests cover model-cost-sensitive acquisition, observation
boundaries, A/B view isolation, candidate/layout validation and risk selection.
The run begins with eighteen paid maximal-layout parity executions before any
new model-driven search. Completion still requires native result auditing and
the remaining diagnosis and continual-skill studies.

### Adaptive physical counterexample acquisition

A new acquisition implementation searches 53 bounded physical scenarios per
development program: initial fixture translations (at most 6 mm in x and 3 mm
in y) and translation-action attenuation with explicit onset, duration and gain.
The host applies these perturbations through the existing reviewed recorder;
scenario identifiers and parameters are absent from runtime policy inputs.
The historical action/monitor pair is fixed to isolate acquisition. Both sides
of each trial execute the same compiled action program, with either no runtime
intervention or fixed checks. Actual emitted alarms, uncorrected alarms,
harmful interventions and repairs unnecessary for binary completion are recorded.
Missing alarm output at legal native termination remains unknown evidence.

The protocol uses twelve shared initial executions, then six new paired trials
per program for each of adaptive and random search. Adaptive search uses a
kernel exploration index divided by estimated execution steps; its scores are
not calibrated posterior risks. The two highest-scoring development cases per
program/arm are fixed before confirmation on a fresh seed. Maximum cost is 108
new physical executions and zero new model requests; the historical generated
pair and its prior acquisition costs remain shared inputs. Shared trials count
once physically, and search branches never consume each other's observations.
This supplies a required mechanism for subsequent counterexample-driven pair
and checkpoint evolution; it does not complete joint learning, risk calibration,
held-out-task transfer or the full A/B/stack/joint comparison.

The [completed audit](../results/counterexample-acquisition-v1-20261112/final-audit.json)
verifies 108 valid native executions, zero new model calls, 4,606 simulation steps
and 852 state queries. In eighteen newly acquired pairs per arm, adaptive search
finds six missed failures (1,530 steps, 280 queries), versus five for random
search (1,566 steps, 284 queries). Adaptive discoveries concentrate on the dual-arm
program; random search also finds PegTransfer failures. Fresh-seed confirmation
retains one of two shortlisted development counterexamples for adaptive search,
and two of four for random search. Both arms additionally expose two failures
among previously successful shortlist cases; those are new failures, not
reproduced development counterexamples. The [v2 analysis](../results/counterexample-acquisition-v1-20261112/final-analysis-v2.md)
keeps these transitions separate. There is no consistent acquisition advantage.

Public traces reveal an actionable timing limitation: an unsuccessful approach
can be followed by a successful lift within the same source cell, leaving only
the later Move result at its existing checkpoint. The new `adaptive_monitor`
proposal interface jointly represents action/monitor/repair code and structural
checkpoint placement. Four tests cover distinct layouts, rejection of duplicate
executable candidates, forbidden layout inputs and exclusion of host/confirmation
metadata from model feedback. Six candidate/source combinations pass native
validation, with actual cuts added to all three source programs. This interface
is now bound to the expanded factorial protocol above; compiler acceptance
establishes neither learned improvement nor better resource allocation.

### Whole-program repair and retrieval controls

The [completed audit](../results/repair-transfer-controls-v2-20261112/final-audit.json)
verifies all 480 executions and twelve Astra requests, 125,020 tokens, 27,494
simulation steps and 1,020 state queries, with no invalid execution or unknown
token cost. All thirty generated target programs pass validation and change the
source AST; no rejection/fallback explains the outcomes. The [full comparison](../results/repair-transfer-controls-v2-20261112/final-analysis.md)
uses the same 160 cases as the earlier diagnosis factorial:

| Method | Clean | Strong | Total | Steps | Queries | New proposal tokens |
|---|---:|---:|---:|---:|---:|---:|
| Shared original | 96/100 | 42/60 | 138/160 | 9,177 | 740 | historical |
| Earlier operator B | 100/100 | 42/60 | 142/160 | 9,167 | 880 | 43,795 |
| Direct full-code generation | 96/100 | 42/60 | 138/160 | 9,173 | 320 | 34,220 |
| Text guidance with code patterns | 100/100 | 42/60 | 142/160 | 9,156 | 320 | 44,916 |
| Whole-code retrieval | 100/100 | 42/60 | 142/160 | 9,165 | 380 | 45,884 |

Both retrieval controls repair the same four clean PegTransfer cases as B, with
no original-success regressions. All seven learner-new task families remain at
97/100 in every method. Text guidance has the same completion outcomes as B with
560 fewer queries and eleven fewer steps; direct generation already removes 420
queries without changing binary outcomes. These observations do not support a
repair-operator advantage over simple retrieval on this bank. Proposal tokens
above exclude shared historical memory acquisition and must be read alongside
the earlier method's paid search/selection executions. The new monitor factorial
must also be compared with these stronger frozen-program baselines before any
efficiency superiority claim; that comparison will be a separately frozen
extension because the expanded monitor protocol is already published.

The [frozen extension protocol](../runs/repair-transfer-controls-v2-20261112/manifest.json)
adds direct whole-program generation, retrieved textual guidance and retrieved
complete-code examples. Each arm receives ten target sources in four fixed
batches (3,3,2,2), the public API and task contract. All twelve proposal calls
finish before any new target execution; there is no evaluation-driven repair or
selection. The maximum new cost is twelve Astra requests and 480 native episodes.
Every arm runs the same 160-case bank as the audited diagnosis factorial; the
prior original cases are shared physical evidence and are not counted again.

Text guidance consists of prior model-generated explanations, failure boundaries
and short structural code patterns from the common initial operator library.
Complete-code retrieval contains the two verified historical before/after
programs from which that library was learned. Public method overlap retrieves
up to three relevant entries. These are declared retrieval adaptations, not
complete ASPIRE reproductions or a pure-prose-only comparison. The memories have
different representations and compression histories, which remain explicit.

All controls may change full native Python control flow and actions. Per-target
candidate validation preserves usable siblings when another target is rejected;
invalid or failed generation executes and records original fallback. Four tests
cover native full-program acceptance, individual rejection, method-based retrieval
and model-view boundaries. Request sizes are 24,688–43,583 bytes. Equal four-call
ceilings do not assert equal tokens or total historical acquisition cost. This is
a post-result control extension: its evaluation bank is hidden from the learner
but already known to the researchers. The initial prepare attempt stopped before
any model/simulator call because archived prompt headers encode different task
horizons; v2 extracts only the API section and supplies each native horizon in
its own target contract. No experiment result was changed.

### Completed active-diagnosis/operator factorial

The [final audit](../results/diagnosis-operator-factorial-v1-20261112/final-audit.json)
reconstructs all 1,306 native executions and twelve Astra requests (271,173
tokens), 71,784 steps and 6,951 queries, with no invalid or unsettled attempts.
Each of five acquisition branches completes twelve full paired experiments;
eighteen evolved operators, proposal views, posteriors and selection are checked.

The [failure-inclusive analysis](../results/diagnosis-operator-factorial-v1-20261112/final-analysis.md)
contains ten tasks x ten new clean scenes plus six manipulation tasks x ten new
strong scenes: 160 evaluations per arm, not 160 normal benchmark scenes.

| Arm | Clean | Strong | Total | All steps | Queries |
|---|---:|---:|---:|---:|---:|
| Original | 96/100 | 42/60 | 138/160 | 9,177 | 740 |
| A: active diagnosis, initial library | 96/100 | 42/60 | 138/160 | 9,177 | 740 |
| B: passive operator evolution | 100/100 | 42/60 | 142/160 | 9,167 | 880 |
| Independent stack | 96/100 | 42/60 | 138/160 | 9,177 | 740 |
| Alternating joint | 96/100 | 42/60 | 138/160 | 9,179 | 820 |
| Random initial-library trials | 96/100 | 42/60 | 138/160 | 9,177 | 740 |
| Single-trace predicted library choice | 100/100 | 42/60 | 142/160 | 9,165 | 920 |

B and single-trace repair the same four clean PegTransfer cases from a held-out
source program, with no original-success regressions. The seven learner-new task
families stay at 97/100 in every arm; there is no new-task success gain. B saves
40 queries relative to single-trace, while using two more steps. A, stack and
random independently select original code; their 160 trajectories exactly match
original. Joint selects a modified operator that improves its selection score
from 4/6 to 5/6 but adds no held-out successes, uses 80 extra queries and two extra
steps. This does not support an active-diagnosis or joint-learning advantage.

The [post-hoc stage analysis](../results/diagnosis-operator-factorial-v1-20261112/learning-stage-analysis-001.md)
reconstructs all 60 search pairs and 30 conditional posterior updates from the
audited evidence, including experiment choices and stopping decisions. Joint
repairs three search pairs; each other search branch repairs two. That search
advantage does not persist into the final evaluation. These observations locate
the loss of measured benefit without identifying its unique cause.

The frozen stopping schedule has no opportunity to save trials: A and joint
allow two pairs per program per stage, and the stopping rule requires at least
two. Stack resets diagnosis between stages that each allow only one active
pair. All five observed stop flags occur at stage endpoints; all five branches
complete twelve pairs, with zero scheduled pairs skipped. Consequently this
study tests experiment selection but provides no rollout-efficiency evidence
for adaptive stopping. Conditional posterior concentration is not verified
physical attribution. A meaningful stopping comparison would require a new,
prospectively frozen protocol with a maximum above the minimum-pair threshold.
This read-only analysis changes no candidate or outcome and incurs no new model
requests or physical attempts.

Actual search costs differ despite common ceilings: A uses two requests/43,336
tokens, B two/43,795, stack four/94,433 and joint four/89,609. Each search branch
uses 24 acquisition executions plus twelve candidate-selection executions; the
six original selection executions are shared. Single-trace reuses the first A
prediction before its prospective outcomes. It is a fixed-library choice control,
not unrestricted direct repair. Historical library acquisition remains separate.
Direct full-program repair, text/full-code retrieval, broader operator matching
and further transfer are still required by the original study.

### Skill-learning pilot: audited negative transfer result

The [completed audit](../results/skill-learning-pilot-v1-20261112/final-audit.json)
verifies 272 native executions, three Astra requests, 69,527 tokens, 12,430
simulation steps and 2,871 queries. No execution or token cost is unresolved.
Two generated structures and their full Python skill versions were actually
compiled, probed and selected. Fixed versions improve selection from 7/12 to
10/12; the routed selection chooses the original program instead.

The [coverage analysis](../results/skill-learning-pilot-v1-20261112/final-analysis.json)
shows that original, selected fixed and selected routed arms all achieve 30/32
on the new evaluation cases, with identical actions and final states. The fixed
arm uses 270 queries versus 148 for original. Crucially, none of the ten target
programs matches a modified learned skill template: all 122 logged fixed-version
invocations execute identity bodies. The routed arm is original-code fallback.
These scores establish neither skill transfer nor successful learned routing.
Exact canonical AST matching is a representation bottleneck that needs broader
API-role abstraction before a larger continual-learning campaign is informative.

A separate [interaction diagnostic](../runs/skill-interaction-diagnostic-v1-20261112/manifest.json)
freezes the two generated structures and tests both single-site and two-site
version assignments. It uses three training programs, exposed selection seed
1215 and fresh seeds 1220/1221, each under clean and strong conditions, at most
324 full executions and zero model calls. Exposed and fresh results remain
separate. A measured interaction requires both assignments to be reached and
compares all four cells from paired initial states. This addresses whether
single-site value estimates miss combined effects; it does not replace the
independent A/B/stack/joint or continual task-order studies.

The interaction diagnostic is now [fully audited](../results/skill-interaction-diagnostic-v1-20261112/final-audit.json):
198 valid full executions, zero model calls, 8,320 steps and 3,031 queries.
The [analysis](../results/skill-interaction-diagnostic-v1-20261112/final-analysis-v2.md)
separates twenty interaction configurations at exposed seed 1215 from forty at
fresh seeds 1220/1221. Every planned assignment in these comparisons was reached.
There are no positive utility interactions and no joint-only successes in either
split. Fresh scenes contain twelve negative utility interactions; these include
two redundant individually sufficient repairs hitting the binary success ceiling.
One bounded-structure combination actually fails where a single modification
succeeds (PegTransfer source 0, clean scene 1221). Therefore hidden positive synergy
does not explain the earlier routing failure in this diagnostic. Composition harm
is observed in one configuration, requiring further learning/validation rather
than a general negative-transfer guarantee. Counts share scenes and controls and
must not be treated as independent trials. Analysis v2 explicitly separates
redundancy from harmful composition; the native experiment and audit are unchanged.

The next representation prototype is isolated in `repro/skill_roles`. It lifts
whole public-API argument expressions into canonical roles, reads immutable
defaults from the native method signatures, and preserves the source order of
argument evaluation. Positional/keyword spelling, coordinate-expression syntax
and whether the caller consumes the return no longer create separate interfaces.
Six tests cover argument side effects, exceptions, return values, nested calls,
invalid binding barriers and PSM/ECM separation. Static compilation of all thirty
programs yields 127 invocation sites over seven interfaces. This broader matching
is not evidence that a replacement is appropriate in every matching context.

The [role-interface parity protocol](../runs/skill-roles-preflight-v1-20261112/manifest.json)
freezes 90 executions: thirty programs at scene 1240, original/role/observed-role
arms, zero model calls. It checks physical identity before allowing learned
versions to use this representation. Atomic API abstraction is a foundation;
learned split/merge hierarchy, conditional competence and continual evaluation
remain required and are not replaced by this preflight.

That preflight is now [fully audited](../results/skill-roles-preflight-v1-20261112/final-audit.json):
90 valid native executions, no model calls, 6,312 steps and 511 queries.
Original, role interfaces and observed role dispatch each achieve 28/30 with
2,104 steps and exactly matching physical trajectories. Queries are respectively
128, 128 and 255, accounting for all 127 observed invocations. Two further tests
execute the same conditional replacement across different expression/keyword
shapes, preserve the non-applicable case, and reject identity/duplicate bodies
or broken return contracts. These are interface tests, not learned task results.

A [bounded role-transfer protocol](../runs/skill-roles-transfer-v1-20261112/manifest.json)
now fixes one Astra request for two conditional full-body versions. Six new
selection cases compare original and both alternatives; the selected candidate
then faces 32 new task/program/scene cases against original. The ceiling is 82
physical executions and one model request; the complete request is frozen at
44,028 bytes. This tests whether the previous zero-match bottleneck is removed
in actual learned deployment before adding more continual-learning stages.
It does not claim learned hierarchy or fitted competence routing. Those, the
independent factorial and task-order studies remain part of the original goal.

The [role-transfer pilot audit](../results/skill-roles-transfer-v1-20261112/final-audit.json)
now verifies all 82 executions and the real Astra request (15,974 tokens), with
no invalid execution or unknown cost. Both generated alternatives improve the
six-case selection from 4/6 to 5/6; the budget/speed alternative wins the frozen
utility tie-break. In [new evaluation](../results/skill-roles-transfer-v1-20261112/final-analysis.md),
original and selected remain 30/32, with no repairs or regressions. Steps change
from 1,808 to 1,807 and queries from 148 to 366. Thirty of 32 physical trajectories
are identical. Thus this pilot does not establish a task-success benefit.

Unlike the previous zero-match study, actual modified skill bodies now execute
140 times across all 24 manipulation cases and all six manipulation tasks.
Eighteen other observed invocations are unchanged; the camera interfaces retain
their separate scope. This resolves a demonstrated source-shape coverage failure,
but matching and replacement execution do not imply that a conditional repair
branch changed behavior beneficially. The current body policies increase query
cost without repairing the remaining evaluation failures. The next learning
design must distinguish these contexts and validate accumulated revisions on old
tasks; simply increasing evaluation seeds would not supply the missing mechanism.

### Completed program–monitor factorial

The [final audit](../results/monitor-factorial-v1-20261112/final-audit.json)
verifies **2,139 valid native executions, 67 model requests, 386,090 known
tokens, 76,050 simulator steps and 16,702 public state queries**. There are no
unsettled attempts, invalid executions or unknown token costs. Fifty execution
matrices, nine candidate records, proposal contexts, runtime decisions, sample
construction, calibration and all nine held-out arms were reconstructed.

The [failure-inclusive analysis](../results/monitor-factorial-v1-20261112/final-analysis.md)
uses six manipulation tasks x ten fresh initial scenes x clean/strong conditions,
**120 episodes per arm**. This is separate from the ten-task 100-scene benchmark.

| Arm | Clean | Strong | Total | All steps | Queries | Deployment calls / tokens |
|---|---:|---:|---:|---:|---:|---:|
| Original | 51/60 | 44/60 | 95/120 | 3,867 | 720 | 0 / 0 |
| Shared seed + fixed checks | 58/60 | 49/60 | 107/120 | 3,666 | 949 | 0 / 0 |
| A: independent pair search | 58/60 | 49/60 | 107/120 | 3,666 | 949 | 0 / 0 |
| B: learned allocation | 58/60 | 49/60 | 107/120 | 3,666 | 739 | 0 / 0 |
| Independent stack | 58/60 | 49/60 | 107/120 | 3,666 | 739 | 0 / 0 |
| Joint search | 58/60 | 49/60 | 107/120 | 3,666 | 739 | 0 / 0 |
| Fixed threshold | 58/60 | 49/60 | 107/120 | 3,666 | 739 | 0 / 0 |
| Periodic checks | 58/60 | 49/60 | 107/120 | 3,666 | 842 | 0 / 0 |
| Direct replanning | 54/60 | 45/60 | 99/120 | 3,929 | 807 | 36 / 171,371 |

Shared seed, A, B, stack, joint, threshold and periodic variants have identical
actions and final states on all 120 paired cases. Relative to original code,
their common changed controller repairs thirteen cases and regresses one.
Independent and joint search add no physical improvement over the shared seed.
B reduces checks from 229 to 19 (210 fewer queries, 22.1% below fixed checks),
but a fixed threshold reproduces both that cost and all physical outcomes.
None of these monitoring arms invokes refresh, local repair or an online model
during held-out evaluation. Thus the learned allocation and joint interaction
claims are unsupported in this distribution. The 19 retained checks also show
that the allocation did not simply remove every observation.

Direct replanning repairs fifteen original failures but regresses eleven
original successes, explaining its net 99/120. Its 36 deployment requests cost
171,371 tokens. These are the registered direct-replanning implementation's
results, not an unrestricted claim about all model-based control.

Costs before deployment remain explicit: A search uses 428 executions and
100,301 tokens in fourteen requests; joint search uses 428 executions and
102,136 tokens in fourteen requests. New shared initialization uses 131
executions and 12,282 tokens; each learned allocation arm uses 24 calibration
executions. Historical seed-pair creation is linked separately and is not free.
These totals are not silently amortized over hypothetical future deployments.

The [discrete cost-frontier report](../results/monitor-factorial-v1-20261112/deployment-cost-frontier-002.md)
and [deployment comparison figure](../results/monitor-factorial-v1-20261112/deployment-cost-frontier-002.png)
recompute all nine evaluation arms from terminal-ledger-bound results and retain
failed attempts in every denominator. Across success, steps, queries, model
calls and tokens, B, stack, joint and threshold have identical aggregate points.
Original also remains nondominated because it uses fewer queries at lower
completion. Under strong disturbances threshold saves one query relative to
B/stack/joint; under clean conditions those learned arms save one query relative
to threshold. Neither one-query difference establishes a robust advantage.
The report retains development/calibration groups and historical initialization
separately. This is a descriptive frontier over observed methods, not a measured
budget sweep, a policy selected on evaluation data, or evidence of equal
end-to-end learning cost. No additional physics or model calls were made.

This completes the registered fixed-distribution factorial. It does not close
the full three-study objective: adaptive physically realizable counterexample
search, learned checkpoint placement inside joint optimization and broader
transfer remain outstanding. The existing paper's main claims are unchanged.

### Executable skill structure and retained versions

The native preflight is now complete and [independently audited](../results/skill-structure-preflight-v1-20261112/final-audit.json):
**120 valid executions, zero model requests, 8,416 simulator steps and 582
state queries**. All thirty programs (ten tasks x three source programs) match
in exact actions, final state, completion, initial state and episode horizon.
Each arm completes 29/30 tasks using 2,104 steps; the original source-2 MisOrient
failure remains in all arms. Original/split/merged each use 125 queries; observed
dispatch uses 207, exactly 82 additional logged invocations. This is functional
parity, not a 100% task success claim or evidence of learned skill benefits.

The subsequent proposal interface accepts two generic structure candidates,
then two full skill-body alternatives against their exact canonical interfaces.
Native compilation rejects undeclared source globals, changed returns, duplicate
versions and invalid ancestry. The intervention engine now executes each probe
from the original initial state, checks the pre-intervention physical prefix,
fits scene-weighted competence values, and retains failures and old-task banks.
Five additional tests cover these contracts. These learning components have not
yet been used for a real Astra skill-learning campaign; sequential orders and
the full A/B/stack/joint comparisons remain required.

The first actual skill-learning [component protocol](../runs/skill-learning-pilot-v1-20261112/manifest.json)
now fixes three Astra requests: two structure proposals, followed by two full
skill-body alternatives for each accepted structure. Each structure has twelve
development cases; up to two modified invocation sites and two versions are
tested with complete paired executions. Twelve disjoint selection cases choose
among fixed versions and learned routing. Three deployment arms each cover
32 new cases: ten tasks x two clean seeds, plus six manipulation tasks x two
strong-disturbance seeds. At most 300 executions are scheduled under a 312-slot
ledger cap. Fixed and routed selection share this pilot's candidate data; this
is explicitly a component experiment, not independently fitted factorial arms.
Static request checks cover 65,985–72,871 bytes and 12–20 canonical templates
for the extreme width fixtures. No learned-skill effect is reported yet.

The new `repro/skill_learning` compiler creates actual parameterized Python
functions from source programs. A structural expression chooses split/merge
boundaries; alpha normalization and optional literal parameters expose identical
templates across programs. Straight-line regions can be extracted within loops,
conditionals and source helpers, while control flow and unsupported lexical
constructs stay in place. Assigned values explicitly return to the original
scope. Template identity includes the public PSM/ECM interface family, so the
same method spelling on incompatible robot APIs does not imply the same skill.

Versions can contain a complete replacement Python skill body, including new
actions and observations, with declared canonical arguments and tuple outputs.
The compiler checks interface agreement and rejects undeclared source globals,
runtime bookkeeping, task identity and private access. The existing native
candidate checker and execution sandbox still validate the whole program.
Retained versions dispatch at actual skill invocations. Competence estimates
use ten public state/structure features, scene-weighted paired values and
support-based abstention to original behavior. Unknown skills do not incur
an unnecessary state query. This is implemented machinery, not evidence that
learned versions improve task completion.

Eleven tests cover alpha/literal reuse, actual split/merge functions, nested
control flow, mutable aliases, return contracts, inserted actions, invocation
specific probes, source-name isolation, support-based routing and native
single-arm/dual-arm/camera candidate validation. A separate compilation check
accepted all ninety split/merged/observed applications across thirty historical
source programs. Native physics remains the deciding parity test.

`scripts/run_skill_structure_preflight.py` freezes **120 executions**: ten tasks
x three source programs x original/split/merged/observed-merged arms, scene 1200.
The first three programs cover single arm, dual arm and full-horizon ActiveTrack.
Actions, final state, native success and horizon must match. Observed original
version dispatch must add exactly one public query per recorded skill invocation.
This stage makes no Astra calls and introduces no hand-authored recovery.
Its auditor recompiles the applications and checks native evidence and costs.

The next learned experiment must propose structural changes, generate full skill
bodies, acquire version-specific counterfactuals, and compare A/B/stack/joint,
flat/fixed structures and single-version replacement over multiple task orders.
Old-task evaluation after each update and learned reuse across task programs
remain required. Compiler parity and simulated-unit fixtures do not close those
requirements. Exception-side partial namespace writes are not guaranteed
equivalent; any Python error invalidates an execution.

### Active diagnosis coupled to operator evolution

The completed search and independent selection phase now has a separate
[reconstruction audit](../results/diagnosis-operator-factorial-v1-20261112/search-audit-v2.json):
**186 valid physical executions, 12 Astra requests, 271,173 known tokens,
7,565 simulator steps and 1,371 public state queries**. Each of A, B, stack,
joint and random used all twelve paired search slots. Eighteen new operator
ancestries, model input isolation, information-gain choices, posterior updates,
stopping rules, tested-only shortlists and independent selections were checked.
This audit excludes the still-running held-out evaluation. It establishes that
the requested coupling was executed, not that it improves transfer.

An initial audit reconstruction used floating-point `0.0` for a zero runtime
model cost that the executor serialized as integer `0`; numeric equality passed
but the posterior's evidence digest correctly rejected the byte-level mismatch.
The auditor now reconstructs the original integer representation. No model
response, experiment outcome or frozen learning code was changed.

`scripts/run_diagnosis_operator_factorial.py` now implements a prospective
coupled search. Its three original operators are disclosed shared historical
initialization from the audited operator component pilot. A-only actively
selects tests from that fixed library; B-only evolves the library using random
paired trials; random-fixed is the acquisition control. The independent stack
uses six passive pairs for operator learning, freezes its library, then spends
six active pairs on diagnosis without further operator updates. Joint uses
twelve active pairs and feeds first-round outcomes into second-round operator
mutation/merging. Both stack and joint make two evolution and two prediction
requests. All model predictions are pre-outcome subjective likelihoods, with
an explicit unmodeled-cause hypothesis; posterior concentration is conditional
on those predictions and is not proof of physical causation.

Each branch has the same twelve pair slots, three programs at four fresh scene
seeds 1102--1105 with alternating clean/strong conditions. Both executions in
each pair pay for the complete native Python program. The next proposal sees
only that branch's paired outcomes and chronological public tool feedback.
Feedback budgets preserve early as well as late tool cells, with omissions
marked. Program hashes are provenance, not runtime routing features. New
requests include the public PSM API contract; the shared historical seed
operators were learned with the earlier full operating-knowledge prompt.

An operator must actually have been tried to enter the final shortlist. At
most two shortlisted operators are compared against original on six separate
selection cases (1110/1111); these results never enter proposal generation.
The original remains an eligible fallback. Single-trace choice uses only the
first A prediction, frozen before its prospective tests. It is a fixed-library
control; unrestricted direct repair and text/whole-code retrieval comparisons
remain required, not silently replaced by this control.

After every branch has frozen its selection, each of seven deployment arms
gets **ten tasks x ten clean scenes**, plus six PSM tasks x ten strong scenes:
**160 cases per arm**, scenes 1120--1129. Seven task source programs are withheld
from new learning, and the three trained families use different source programs.
Researcher exposure remains. No-match camera execution measures coverage and
regression, not successful transfer of a camera repair. Deployment makes no new
model calls. This study still uses local call-expression transformations.

The scheduled maximum is **1,306 physical attempts and twelve model requests**,
within hard global ceilings of 1,320/12. Branch ceilings are 196 physical
attempts and four requests. Actual usage is intentionally reported separately:
A-only and B-only need at most two requests, stack and joint four, random zero;
single-trace shares the first A prediction and must be charged that shared
input. Equal ceilings are not equal consumed tokens or wall time. Historical
source/seed learning costs stay separate. Seven tests cover acquisition,
paired-evidence reuse rejection, shortlist support, public feedback and the
different stack/joint feedback paths. These tests do not establish benefit.

The full three-study objective remains open, especially unrestricted retrieval
controls, broader operator expressivity and the skill-structure/version study.

### Independent and joint multi-action study

`scripts/run_monitor_factorial.py` freezes a new PSM study with the strongest
published component-pilot pair as shared initialization. It gives independent
program/monitor search and joint search two Astra requests of two candidates
each. Every candidate gets the same intervention acquisition caps: four
checkpoints per development case, considering the entire reachable program,
plus one real model intervention per development program. Checkpoint selection
combines public discrepancy with coverage of early and late cells. Checks,
cached local repair, dual-arm refresh and actual model calls are charged.

Independent A search receives fixed-check outcomes and paired interventions,
but no fitted allocator or learned deployment scores. Joint search fits an
allocator for each candidate and feeds its outcomes into the next search
round. The independent stack fits its allocator only after A selection is
written. B-only uses the shared seed pair. A and joint have equal proposal
and acquisition caps, not a claim of exactly equal consumed tokens or rollouts.

Development uses three programs at scene 1050 with clean, long attenuation,
strong attenuation and fixture translation. Calibration uses scene 1052.
Evaluation is six PSM programs, ten scenes 1060–1069, clean and strong
attenuation (120 cases per arm). Arms are original, seed with fixed checks,
A only, B only, independent stack, joint, threshold, periodic and direct
model replanning. Three task families are withheld from this learner's search;
historical researcher exposure remains. Calibration is empirical, with six
cases and three scene clusters, and cannot establish a population safety bound.

The action-value fit charges actual model tokens and request time in addition
to environment steps and state queries. It abstains outside observed feature
ranges with declared margins and falls back to a paid check. Invalid execution
does not count as a success even if physics briefly reaches the goal. Failed
and unknown-cost attempts remain in the ledger. Protocol ceilings are 2,700
physical attempts and 650 model requests; these include search, calibration,
and evaluation. The maximum from the scheduled loops is 2,535 attempts and 625
requests, before reductions from unreachable checkpoints or rejected proposals.

This study uses fixed realizable disturbance conditions for counterexamples.
Learned adversarial disturbance synthesis, ECM support, additional source
programs, other environments, and the full diagnosis and skill-structure
studies remain required. Preparing this protocol is not an experiment result.

The first [settled-evidence snapshot](../results/monitor-factorial-v1-20261112/snapshot-01.json)
audits 53 new physical attempts, all valid, with 2,136 simulation steps and
368 public state queries. No model request had settled at this snapshot;
four physical attempts were pending and are not counted as completed. The
24 original/no-op executions match exactly. Development completion is 8/12
for the original and 11/12 for the shared seed pair, both without checks and
with fixed checks. Fixed checks increase queries from 80 to 109 without
repairing the remaining strong-attenuation bimanual failure. This is shared
initialization evidence, not a result of the new joint search. The run remains
active beyond this snapshot. The auditor replays recorded transport decisions
offline, including support-based fallback, without issuing any model calls.

Shared-initialization learning has now produced **71 paired samples**: 28
checks, 28 local repairs, 12 dual-arm refreshes and three actual Astra repairs.
None has positive cost-adjusted utility. The fitted allocator completes 11/12
development cases with 476 actions and 81 queries, versus 11/12, 476 actions
and 109 queries for fixed checking. The same policy without checks uses 80
queries, so there is still no extra completion benefit from allocation.
See [the shared-seed summary](../results/monitor-factorial-v1-20261112/seed-learning.json).

The three online requests consumed **12,282 tokens**. Two proposals passed
validation; the third used the source global `handoff1`, which the frozen local
repair contract does not allow, and its 5,591 tokens remain charged. It was
not executed or manually rewritten. This is an interface rejection, not
evidence that the proposed physical repair would have failed. Independent A
search has subsequently obtained two new valid candidates in one **22,895-token**
request. One retains the seed control edits while narrowing the monitor; the
other proposes a live transport offset before release, since a boundary-only
monitor cannot intervene between delivery and release in the same source cell.
These candidate rationales are hypotheses; their physical comparisons are in
progress. The independent and joint branches remain isolated.

The [next audited checkpoint](../results/monitor-factorial-v1-20261112/seed-audit.json)
now covers **139 physical attempts**, all valid, **four real model requests**,
**35,177 tokens**, 5,656 simulation steps and 1,137 public state queries. It
includes complete shared-initialization learning and the first eight physical
trials of the first A candidate. Four more attempts were pending at snapshot
time. The auditor verifies proposal-to-program compilation, actual continuation
and allocation decisions, paired intervention values, the fitted seed model,
and isolation of A's first feedback request. This is a live-study checkpoint,
not the nine-arm held-out result.

The frozen Linux run uses `aux` for auxiliary executions; that name is reserved
by Windows. Those bytes are published in a hashed archive so an ordinary
Windows Git checkout remains possible. Before auditing a fresh checkout,
restore the original paths **inside WSL**, with the simulator Python:

```bash
python scripts/package_monitor_factorial.py --restore results/monitor-factorial-v1-20261112/native-aux-seed.tar.gz.json
```

Later checkpoints can add another `native-aux-*.tar.gz.json` manifest. Restore
each such manifest in WSL before auditing the complete published snapshot.
The restorer checks archive/member hashes, rejects unexpected paths and links,
and never overwrites differing evidence. Existing matching native files are
only verified. Other raw evidence remains directly available in the run folder.

The [independent-A checkpoint](../results/monitor-factorial-v1-20261112/independent-a-audit.json)
verifies **559 physical attempts**, all valid, **17 model requests**, **112,583
tokens**, 22,625 simulation steps and 5,100 public state queries. These new
costs include shared initialization and the complete independent-A search.
All four proposed candidates complete 11/12 fixed-check development cases,
matching the shared seed. The frozen tie-breaking rule selects
`caps_bounded_release_settling`, with exactly the seed's completion and measured
step/query utility. A selection exists before independent-stack fitting; no
learned allocation model was fitted for any A-search candidate. The joint
branch remains in progress. This is development evidence, not a held-out gain.

### Learned statement-boundary placement

The running factorial retains its frozen original-cell interface. A separate
`boundary_learning` experiment addresses a concrete expressivity gap identified
by its real proposals: delivery and release can occur in one Python cell, so
a cell-boundary monitor has no opportunity to inspect between them.

Astra now proposes a program/monitor pair plus a structural boundary priority
expression. The expression sees only declared syntax features (public moves,
queries, gripper calls, adjacent literal release, compound statements, relative
position and remaining code-cell capacity). It ranks top-level statement cuts
across every supplied program. Original boundaries remain, compound statements
stay atomic, and each candidate retains at most 15 cells including runtime,
reserving the native validator's sixteenth slot for a possible online repair.
The compiler verifies the entire ordered statement AST is unchanged by cuts.

The separate pilot uses two requests of two candidates, six development cases
(three programs, scene 1080, clean/strong attenuation) and twelve final cases
(scenes 1081/1082). Each candidate is tested with original versus learned cuts
and with checks disabled versus enabled. Exact physical parity of the two
no-check arms is required for selection. Twelve original/max-cut parity trials
precede generation. The ceiling is **168 physical attempts and two model calls**.
This adds learned placement to contribution A; it does not substitute for
multi-action allocation, full factorial comparison, camera tasks, learned
disturbance synthesis or either of the other two research schemes.

The placement study has finished all **168 physical attempts**, with two valid
Astra proposals totaling **55,830 tokens**, 6,420 simulation steps and 1,335
public state queries. See the [complete audit](../results/boundary-learning-v1-20261112/final-audit.json).
All four generated candidates complete 5/6 development cases. The second-round
`safe_hover_completion_one_cut` wins among placement candidates by the frozen
cost tie-break, but still costs more than its own no-check ablation. Its four
control rewrites are exactly the shared seed's rewrites; they are not a new
discovery of this experiment.

| Independent placement evaluation | Native success | Simulation steps | State queries | Paid checks | Monitor alarms / repair invocations |
|---|---:|---:|---:|---:|---:|
| Original programs | 4/12 | 479 | 80 | 0 | 0 / 0 |
| Shared control edits, original cells, no checks | 10/12 | 459 | 80 | 0 | 0 / 0 |
| Same control edits, learned cells, no checks | 10/12 | 459 | 80 | 0 | 0 / 0 |
| Same control edits, original cells, checks | 10/12 | 459 | 110 | 30 | 0 / 0 |
| Same control edits, learned cells, checks | 10/12 | 459 | 114 | 34 | 0 / 0 |

The two no-check layouts have identical physical trajectories. Neither checked
arm raises a monitor alarm or invokes repair in final evaluation. Both retain
the two no-check failures, so the observed deficit is missed detection under
these generated conditions, not an executed repair that fails. The four extra
checks caused by learned placement add observations without changing task
completion. The six gains over original programs already occur without checks
and belong to the shared control edits. These twelve cases provide no evidence
of a benefit from learned placement. They are scene holdouts within three
known task programs, not new-task transfer or a population error-rate estimate.

This scoped negative result does not justify scaling this placement candidate.
The frozen full factorial continues independently. The next diagnosis work must
couple actual interventions to operator learning and test single-trace and
retrieval alternatives; learned skill structure and continual version comparisons remain outstanding.
Historical initialization and source-generation costs are separate shared inputs,
not included in the 55,830 newly consumed tokens.

### Earlier monitor component pilot

The first monitor pilot compiles generated policy/monitor/repair pairs into
native PSM Python programs. It observes `move_to` endpoints using actual public
state queries. Allocation features use the previous queried state and current
Move return before a paid check. A generated monitor may trigger a generated
repair; at most two repairs execute per episode under the original horizon.
This first action space is continue versus observe-and-conditionally-repair.
Online model escalation, ECM, direct replanning, broader counterexample search
and full independently fitted A/B/stack/joint studies remain required.

Three programs (NeedlePick source 1, PegTransfer source 0, BiPegTransfer source 2)
use development scene 1020 and independent calibration scene 1021, each clean
and with physical action attenuation. Evaluation uses scenes 1022/1023, clean
and with stronger attenuation. Initial instrumentation must match original
actions, states, success, steps and queries in 12 physical parity episodes
before the first model request. Seven mechanism tests include cached feature
timing and rejection of completed conversations containing Python cell errors.

Two Astra rounds propose two pairs each. Per pair, full paired native replays
compare no checks with a single check at each of the first four reachable
checkpoints. A scene-weighted ridge model fits the observed utility difference
(success minus 0.005 steps minus 0.01 queries). This estimates the entire
observation/monitor/repair pathway, not information value in isolation.
Always-check and learned-check executions provide physical feedback for the
second round. Feedback selects up to two examples per pair by regression,
failure, then query cost; only eight events and the final 3000 characters of
the last Python output per example enter the request, with truncation disclosed.
Example identities omit scene seeds and conditions; complete raw outputs remain
archived. Repeated probes/conditions of the same scene share one fit cluster.

Pair selection precedes calibration. Thresholds -0.05, 0, 0.05 are compared with
always checking on independent calibration outcomes; thresholds adding any
failure are rejected. This small empirical constraint is not a safety guarantee.
Held-out evaluation compares original, changed policy without checks, always,
fixed failure-threshold, periodic and allocated checks. Every failed proposal,
compilation, rollout and model cost is retained. The frozen ceiling is **two
model calls and 276 physical episodes**, including parity, search, calibration
and evaluation. It is component evidence, not completion of the full monitor
study.

The [first-round checkpoint audit](../results/monitor-learning-pilot-v1-20261112/round0-audit.json)
now verifies **96 physical episodes**, comprising 12 exact instrumentation-parity
episodes and 42 episodes for each of two generated candidates. All 96 executions
are valid. This snapshot charges **one Astra call, 23,899 tokens, 3,887 simulation
steps and 743 public state queries**. Later search/calibration/evaluation is
outside this checkpoint and still running at publication.

| Development candidate | No checks | Always check | Learned allocation |
|---|---:|---:|---:|
| Original source programs | 4/6 | — | — |
| Budgeted endpoint completion | 4/6 | 5/6 | 4/6 |
| Proactive caps and live delivery correction | 6/6 | 6/6 | 6/6 |

Always checking issues 28 checks per candidate across six episodes. Learned
allocation issues zero. The first candidate's successful extra repair happens
at checkpoint 6 (zero-based), beyond the frozen probe indices 0–3. Its 22 usable
single-check training labels are all negative; the allocator consequently misses
that benefit. The second candidate succeeds through policy edits alone and its
monitor performs no repairs. Its 22 fitted labels are also all negative. Each
fit contains only three scene clusters, not 22 independent failure examples.
These results motivate coverage-aware intervention acquisition and better
abstention under missing evidence; they do not establish a joint-method gain.

The second Astra request returned two revisions but both identifiers exceeded
the validator's 40-character limit (42 and 44 characters). That limit had not
been exposed in the original tool schema or prompt. The
[rejection record](../results/monitor-learning-pilot-v1-20261112/round1-rejection.json)
preserves the original response, reason and **35,255 tokens**. Neither candidate
was renamed or executed. This is an interface defect, not an experiment showing
that the proposed revisions fail. A separate future schema in
`repro/monitor_evolution/proposal.py` now declares the exact identifier contract;
it is not substituted into the frozen v1 run. A fresh protocol and charged
request are required to obtain actual second-generation co-evolution evidence.

The v1 dispatcher has completed **192 episodes and two model requests**. The
[final audit](../results/monitor-learning-pilot-v1-20261112/final-audit.json)
verifies all attempts, raw evidence, paired states, fitted values, calibration
and accounting, with zero errors and zero invalid executions. Evaluation
compares six arms on the same 12
held-out program/scene/condition cases:

| Evaluation arm | Native completion | Simulation steps | Public state queries |
|---|---:|---:|---:|
| Original programs | 6/12 | 474 | 80 |
| Changed policy, no checks | 10/12 | 447 | 80 |
| Always check | 10/12 | 448 | 137 |
| Fixed reached-status threshold | 10/12 | 447 | 89 |
| Periodic checks | 10/12 | 447 | 112 |
| Calibrated learned allocation | 10/12 | 447 | 80 |

The allocator selected threshold zero on six independent calibration episodes
(three scene clusters); all tested thresholds and always checking completed
5/6 calibration cases. Deployment issued no additional checks. The observed
completion improvement comes from the generated policy edits. Always checking
performed one extra physical repair on an episode that also succeeded without
it, while the two bimanual strong-attenuation failures remained unflagged.
Learning to skip checks matches the no-check ablation here; it does not beat it.
In both remaining failures, every queried public state reports `holding=False`,
whereas the generated monitor requires `state.holding` before flagging. Its
admissible failure class therefore excludes the observed unsuccessful grasp
pathway. These are post-evaluation observations; they were not used to select
the candidate or calibrate the allocator. Future counterexample acquisition
must cover missing action effects as well as short transport endpoints, and
future evaluation must use fresh held-out scenes.
Total new cost, including the rejected second proposal and all development and
calibration runs, is **59,154 tokens, 7,541 simulation steps and 1,539 queries**.

The next monitor iteration must sample reachable later checkpoints, account
for unsupported decision regions, expose all interface constraints, and obtain
valid feedback-driven program/monitor revisions. These are prerequisites for
the full independent A/B/stack/joint comparison, not substitutes for it. The
active-diagnosis/operator study and skill-structure/version-routing study remain
in scope, including transfer and continual-task-order evaluation.

### Native multi-action continuation and the factorial study

The next implementation connects actual runtime model calls to native Python
continuations. It keeps the source cells and their shared namespace, inserting
an intervention between completed cells. It does not pretend that a simulator
snapshot restores a Python stack. The selector sees an emitted public summary
containing the latest cached observation, its age, the public Move result and
remaining native steps. Neither host-side physical state nor scene identity is
an allocation feature. A separate cache per arm prevents cross-arm confusion.

The available PSM pathways are continue; observe one arm and run the generated
monitor; refresh both arms when available and run the monitor; invoke the local
repair using cached information; or request a validated Astra repair body and
then continue the unexecuted source cells. The last pathway executes a real
model request, not a cached simulated answer. Native success and the 50-step
horizon remain fixed. Runtime calls have a 75-second request limit inside the
native 120-second episode wall budget. The model cannot mutate compiler-owned
bookkeeping or read undeclared source globals. Rejected requests retain costs
and fall back to the existing continuation; a Python execution error aborts the
continuation and invalidates the attempt.

Before fitting learners to this expanded action space, a frozen integration
matrix uses the three existing source programs at scenes 1040/1041, clean and
under strong physical attenuation. It requires 24 original/no-op parity runs,
then matched intervention trials on a published seed pair. A public discrepancy
rule selects among **all observed cell checkpoints**, including later ones.
Every case receives check and local-repair probes if eligible, dual-arm cases
also receive a refresh probe, and one predeclared control-failure-preferred case
per program receives a real online model attempt. The ceiling is **67 physical
episodes and three model calls**. This verifies runtime capabilities and costs;
it does not itself supply a fitted resource allocator or factorial evidence.

The subsequent factorial study must distinguish these learners explicitly:

| Arm | Program/monitor search | Runtime allocation |
|---|---|---|
| Original | None | Native source execution |
| Shared seed reference | Frozen prior pair | Fixed checks |
| A only | Search using fixed-check counterexamples | Fixed checks |
| B only | Frozen prior pair | Fit paid-action values |
| Independent stack | Freeze A-only output before fitting B | Fit B afterward; A never sees B feedback |
| Joint | Search sees allocation failures, intervention values and costs | Refit and validate as the pair changes |

Fixed-rate/threshold controls and direct model replanning use the same public
interface and declared budgets. Search requests, model interventions, rejected
outputs and full replay prefixes all count. Shared historical inputs and reused
physical controls are disclosed; separate learners cannot borrow each other's
search outcomes. Counterexample search must include missing grasp effects and
later delivery failures. ECM observation/action support, ten-task coverage,
held-out task/program transfer and independent calibration remain required
before closing the monitor study.

The integration matrix has executed all **67 physical episodes and three actual
Astra requests**. The [audit](../results/monitor-runtime-v2-20261112/final-audit.json)
replays the exact source/intervention scheduling using archived responses and
checks every physical prefix and budget claim. It reports 66 valid executions
and one runtime error. All 24 original/no-op parity executions match exactly.
The 12-case control, single-check and cached local-repair arms each complete
8/12; additional checking/repair increases queries from 80 to 92 without changing
physical actions. Four dual-arm refresh trials complete 0/4. These are fixed
intervention-path tests, not learned allocation results.

All three online proposals pass validation and execute in the live session.
They consume **13,888 tokens**, with request durations approximately 15, 29 and
57 seconds. The online subset's paired control completes 2/3. Native environment
completion is also 2/3 after online intervention, but only one completed episode
is valid in the v2 runtime: in NeedlePick, the model repair finishes the task
early, and native PyRUA returns `episode_finished=terminated` for the pending
source cell. The new scheduler incorrectly demands a checkpoint from that
legitimate native no-op. This failure is retained; it is not counted as a valid
method success. Total integration cost is **2,705 physical steps and 507 state
queries**, including the invalid episode.

A separately versioned correction recognizes native terminal feedback and
continues dispatching remaining source cells and finish through the native
runtime. It preserves the frozen v2 files and data. Three additional paired
physical executions reuse the exact accepted repair bodies, with **zero new
model calls**. Replayed request context must match apart from the final measured
`elapsed_s` field in native tool output. The correction must preserve initial
state, all physical actions, final state and query count. It cannot retroactively
change the original invalid attempt or claim three new independent Astra samples.
The [correction audit](../results/monitor-runtime-terminal-v1-20261112/final-audit.json)
now verifies all three paired executions as valid, including exact physical
equality and identical pre-intervention prefixes against the no-intervention
controls. Native completion remains 2/3, the same as the matched control subset.
The correction adds **124 simulation steps and 23 queries**, with zero new model
requests or tokens. It fixes the integration error without relabeling the old
invalid attempt. Three targeted tests cover terminated and truncated native
feedback, rejection of genuinely missing checkpoints, and request-context
equality that ignores timing but still rejects changed state.

The NeedlePick model intervention reduces physical steps from 34 to 32 while
adding one state query and an approximately 15-second model request. PegTransfer
keeps its successful 43-step trajectory length, and the failed bimanual episode
still consumes 49 steps; each also adds a query. This is evidence that actual
online decision costs must enter B's value estimates, not evidence that more
model reasoning improves reliability. The five PSM runtime pathways are now
available for the full factorial learner. ECM support, learned multi-action
values, counterexample-driven joint updates and the independent A/B/stack/joint
comparison are still required; the other two studies also remain active.

The 40-attempt native Python parity preflight is complete: all initial states,
actions, duration-stripped public traces, final states and outcomes match the
audited baseline, including all duplicate executions and 500-step ActiveTrack.
The [audit](../results/program-learning-preflight-v1-20261112/final-audit.json)
has zero errors and zero missing attempts. This is executor evidence, not a
learning-method success rate.

Dependency analysis, noisy active acquisition, immutable budgets and structural
AST rewrite induction pass 14 mechanism tests. The Astra proposal pipeline has
five additional tests covering ancestry, inadmissible identity features, cost
retention after rejection, model/usage/truncation validation and credential
redaction. These tests use synthetic proposals and do not prove empirical
repair, transfer or probability calibration.

The first diagnosis mechanism pilot freezes three historical failures
(NeedlePick source 1, PegTransfer source 0, BiPegTransfer source 2), one Astra
request per failure and two complete program interventions per accepted
proposal. Active and random acquisition share the initial proposal but have
separate execution ledgers: at most two fresh pairs per case and arm, 24 new
episodes total, on development scenes 1001 and 1002. Each pair runs the original
and intervention from the same initial state. Proposal predictions have an
explicit unmodeled-cause hypothesis and remain uncalibrated. The learner sees
only the native prompt with the scene seed removed, source code, actual tool
outputs, dependency analysis and the independent task verdict.

This bounded pilot isolates experiment selection. It is not the complete
diagnosis study: learned operator evolution and transfer, full A/B/stack/joint
comparisons, the monitor study and the skill study remain pending. New program
generation and every failed/invalid attempt are charged. Existing paper results
remain unchanged.

### Executed diagnosis pilot and source-failure validation

All three Astra requests produced statically accepted experiment proposals.
The 24 new-scene executions finished and passed the
[pilot audit](../results/program-learning-diagnosis-pilot-v1-20261112/final-audit.json).
Each arm executed six paired comparisons (12 physical episodes): every original
and intervention succeeded. Active and random selection therefore both have
zero gains and zero regressions, with identical 434 simulation steps and 134
state queries per arm. These observations do not establish active acquisition
superiority. In particular, high conditional posterior confidence is not a
substitute for an observed decision benefit or calibrated attribution accuracy.

Both frozen interventions were then tested on each original failure, with one
fresh original execution shared by the two interventions. The nine additional
episodes passed the
[source-failure audit](../results/program-learning-failure-validation-v1-20261112/final-audit.json).
All original failures reproduced with identical actions and final states.

| Development failure | Original | e0: transport budget / release dependency | e1: live coordinate correction |
|---|---|---|---|
| NeedlePick, source 1, scene 1000 | failure, 34 steps | success, 37 steps | failure, 34 steps |
| PegTransfer, source 0, scene 1000 | failure, 49 steps | success, 47 steps | failure, 49 steps |
| BiPegTransfer, source 2, scene 1000 | failure, 43 steps | success, 40 steps | failure, 43 steps |

This provides three verified repair examples, not six independent failure
samples. Astra saw these failures before proposing the interventions. The
proposals also introduced termination guards; the bimanual proposal used
helper functions and shared live-geometry substitutions. e0 changes both the
transport allowance and release dependency in the bimanual case. Consequently,
the experiment supports the observed program repair, not an isolated causal
effect for every individual edited expression. The audit reports exact and
numerically tolerant common action prefixes to make these differences visible.

New costs for this stage: **3 Astra calls, 71,696 reported tokens, 33 physical
episodes, 1,244 simulation steps and 382 state queries**. Provider token usage
is known for all three requests; model-request wall time totals approximately
281 seconds. The source-failure validation reuses the three generated proposals
and does not charge them a second time. These costs exclude the separately
reported 40-case parity preflight and historical source-program generation.

The first mechanism finding is that the selected failures expose local motion
caps and premature releases, which Astra can already infer confidently from a
single trace. More diagnostic trials have not yet shown an advantage over that
information. The next diagnosis iteration must constrain code edits more
precisely, learn executable transforms from verified patches, include the
single-trace repair control, and test whether operator reuse changes experiment
selection or repair cost. Expanding this successful development repair into a
general or novel method is still outstanding. Both other studies and all full
A/B/stack/joint comparisons remain in scope and incomplete.

### Operator-learning component pilot

The next frozen pilot learns **local call-expression transformations**, with
captured expression roles and explicit structural applicability predicates.
Nonmatching code and unmentioned keyword arguments remain intact. This grammar
does not yet represent arbitrary statement edits or learned skill boundaries.
Seven tests cover role consistency, keyword preservation, lexical selection,
numeric applicability, invalid names/identity use, native candidate lineage and
population ancestry. They do not establish empirical transfer.

Only NeedlePick source 1 and PegTransfer source 0 verified repair examples enter
the operator learner. Development uses those two programs at scenes 1000/1001.
Astra proposes three operators; native execution scores the population. A second
Astra request receives all development scores and up to two public failure,
regression or high-cost examples, then proposes two mutations and one merge.
The selected operator competes with the unchanged original under a frozen
success/regression/step/query objective. All proposals, failed applications and
execution faults are retained. Selection never reads transfer outcomes.

Transfer uses NeedleRegrasp source 0, GauzeRetrieve source 0, NeedlePick source 2
and PegTransfer source 2 at scenes 1010/1011. It includes task-program holdout
and source-program holdout; the researcher has previously seen these SurRoL
tasks. Initial and evolved selections are compared with shared fresh original
controls. No-match fallback and coverage are explicit. Repeated policies, if
evolution retains the first generation, are not independent evidence of benefit.
The cap is **2 model calls and 52 physical episodes**, with four isolated native
execution processes per matrix. This remains a component pilot; the complete
diagnosis A/B/stack/joint and both other studies are still required.

The pilot has now executed both generations and all **52/52** episodes. The
[final audit](../results/operator-learning-pilot-v1-20261112/final-audit.json)
reconstructs operator applications, model feedback, native initial-state pairs,
budget claims and development-only selection; it reports no errors. Six
operators were proposed and evaluated, including two mutations and one merge.
There were no rejected applications in this batch. All seven compiler tests
also passed in the Linux experiment environment.

| Frozen transfer arm | Native success | Simulation steps | Public state queries |
|---|---:|---:|---:|
| Original programs | 7/8 | 279 | 40 |
| Initial selected operator | 8/8 | 276 | 58 |
| Evolved selected operator | 8/8 | 276 | 50 |

Development success rose from 2/4 for the original programs to 4/4 for the
selected initial and evolved operators. The initial winner was
`distance_estimated_delivery_budget`; the evolved winner was
`bounded_vector_and_planar_extension`. The latter was selected before transfer
evaluation because it retained development success with fewer state queries.
The merge candidate was actually evaluated but did not win the frozen tie-break.

The sole transfer gain was **PegTransfer, source 2, scene 1011**: failure after
48 steps became success after 45 steps. This is source-program transfer within
a task family used for learning. The two learner-held-out task programs
(NeedleRegrasp and GauzeRetrieve) were already successful and stayed successful;
this batch does not establish a repair gain on a new task family. Structural
matching covered all eight cases, but runtime guards can preserve original
behavior; the audit separately reports equality of applied action sequences.

Evolution saved eight state queries relative to the initial operator across
the eight transfer episodes (58 to 50), with identical success and step counts.
It still used ten more queries than the original programs. Aggregate step
counts include an original failure and therefore do not establish a speedup on
matched successful executions. These small development/transfer counts do not
establish statistical superiority or pay back the search cost by themselves.

This stage consumed **44,116 reported tokens in two Astra calls, 1,956
simulation steps and 284 state queries**, including all 52 search and transfer
episodes. Model-request wall time was approximately 180 seconds. Combined with
the preceding diagnosis and source-failure pilot, the new learning work totals
**85 physical episodes, five model calls, 115,812 tokens, 3,200 simulation steps
and 666 state queries**. The 40-case parity preflight and historical program
generation remain separately accounted shared inputs.

The next implementation focus is the monitor/program study: explicit paired
program/monitor search, paid-observation decisions, independent calibration and
physical counterexamples. The skills study remains required. The diagnosis
study still needs joint A/B feedback, single-trace/text-or-code-retrieval
controls and the full A/B/stack/joint comparison; this component result does
not close that study.

### Additional overlap checks, 2026-11-12

Primary sources were checked again while the operator pilot ran. These are
related-work findings, not claims that the proposed methods are novel.

| Source | Established overlap | Consequence for the remaining studies |
|---|---|---|
| [RSI-Anything, Sections 2 and 5](https://arxiv.org/html/2610.13912v1) | Predictive selection, feedback-driven changes, conditional predictor adaptation and policy/predictor compatibility checks already form a coupled improvement loop. | Joint updates or retained compatible versions alone are insufficient. The monitor study must measure the value of paid runtime observations and interventions as the executable policy changes. |
| [Embodied Turing Machines / COAP, Sections 3 and Appendix A.2](https://arxiv.org/html/2610.12369v1) | Stateful robot code, a shared library, inheritance and opt-in extensions are used for cross-task reuse while preserving old execution paths. | A shared code library or adding compatible task branches is insufficient. The skills study must actually learn and revise boundaries, then evaluate observable-state version selection and old-task regressions under multiple task orders. |
| [RoboMonitor, Section VI-C](https://arxiv.org/html/2609.30715v1) | A learned causal monitor is integrated with task progression and predefined recovery; detection, false triggers and completed tasks are evaluated separately. | Counting only task success is insufficient for the monitor study. Monitor error, intervention benefit and observation cost require separate measurements. |
| [No Free Checker](https://arxiv.org/abs/2609.09250) | The survey distinguishes verifier availability/cost from how credible its judgments are and discusses validation of the verifier. | Preserve an independent task outcome and separate calibration data; cheap or frequent judgments are not automatically reliable ones. |

The intended distinctions are research questions to test. In particular, the
current local-expression operator pilot neither implements the proposed monitor
co-evolution nor learns skill boundaries. The remaining experiments must not
rename operator variants as those two studies.

### Program-library learning overlap check, 2026-11-13

The skills study also intersects with program synthesis, beyond robot-specific
repair systems. The following primary sources were checked while the frozen
experiments continued. This review changes interpretation, not their search
budgets, selection rules or evaluation cases.

| Source and reading scope | Established mechanism | Implication for our claims |
|---|---|---|
| [DreamCoder, abstract](https://arxiv.org/abs/2006.08381) | Alternating program search and abstraction learning builds compositional symbolic libraries, with neural search guidance. | Growing reusable abstractions from experience is established; a growing robot skill library alone is not a new contribution. |
| [Stitch, abstract](https://arxiv.org/abs/2211.16605) | Corpus-guided top-down synthesis discovers library functions that capture shared program structure; compression measures library quality. | Structural pattern matching, parameterized shared functions and compact code alone do not establish a new learning principle. |
| [LILO, Sections 2–3 and Algorithm 1](https://arxiv.org/html/2310.19791v2#S3) | LLM-guided synthesis is combined with symbolic compression, program rewriting and generated documentation in an iterative library-learning loop. | Combining an LLM with abstraction discovery and reuse already has a close precedent. Description length is also an established objective. |

The narrower hypothesis in this project is that **physical failure and repair
evidence should influence skill boundaries jointly with observable-state
selection among incompatible executable versions**. This is a proposed
distinction, not an assertion that these papers or the wider literature lack
every component. The evidence must connect a changed boundary to changed
intervention effects and routing decisions, then to held-out completion, cost
or regression behavior. Merely counting more functions cannot establish that
connection.

The current implementation also needs precise terminology:

- [`structure_metrics`](../repro/skill_group_learning_v3/evidence.py) measures
  zlib-compressed emitted source bytes, repeated interfaces, and action calls
  within probed groups. These are structural surrogates, not a learned grammar
  description-length objective or proof of semantic abstraction.
- `select_candidate` in the same file orders native successes, regressions and
  runtime utility before structural criteria. Structural and validation-cost
  terms act later in a lexicographic ordering; they are not a jointly optimized
  scalar objective equivalent to LILO's library-compression formulation.
- [`feedback_view`](../repro/skill_group_reachable/search.py) gives the joint
  branch competence estimates and group-intervention evidence; A-only feedback
  excludes learned routing outcomes. This is an implemented feedback distinction,
  whose practical benefit still requires the A/B/stack/joint comparison.
- [`acceptance`](../repro/skill_group_reachable/continual.py) screens paired
  calibration episodes for old-task regressions and improvement. Rejecting every
  update can preserve old performance without demonstrating accumulated skill.

Fixed boundaries, atomic groups and single-version replacement test particular
mechanisms. None is a reproduction of DreamCoder, Stitch or LILO. If the full
study supports pursuing the skills method, a separately frozen follow-up should
compare failure-informed boundary search with a compression-driven abstraction
control using the same source corpus, admissible code transformations, router,
and total development budget. It must be described as an adapted control unless
the original algorithm is actually reproduced. No such new comparison is
claimed here, and no current evaluation outcomes may become its training data
without a newly separated held-out evaluation.

### Active debugging and learned repair overlap check, 2026-11-13

[AutoSD, Section 3](https://link.springer.com/article/10.1007/s10664-024-10594-x)
already uses LLM-generated hypotheses, executable debugging experiments and
observations before producing a patch. [Getafix's authors' technical
description](https://engineering.fb.com/2018/11/06/developer-tools/getafix-how-facebook-tools-learn-to-fix-bugs-automatically/)
explains AST edit extraction, anti-unification, hierarchical pattern learning
and context-sensitive ranking of repairs. Consequently, an experiment-driven
debugging loop or a reusable AST patch pattern is not, by itself, a new
contribution of our diagnosis study.

Our implementation combines explicit noisy outcome predictions and paid paired
physical interventions with executable repair operators. The information-gain
calculation and Bayesian update in
[`ActiveDiagnosis`](../repro/program_learning/active.py) are standard mechanisms;
their presence does not establish a new acquisition principle. The specific
research hypothesis concerns whether intervention selection and operator
evolution help each other under a common physical experimentation budget, and
whether the resulting repairs transfer to learner-held-out programs.

That claim currently lacks positive joint-performance evidence. The published
[learning-stage analysis](../results/diagnosis-operator-factorial-v1-20261112/learning-stage-analysis-001.md)
shows that joint search's additional development repair did not increase final
evaluation success, and its stopping flags saved no scheduled pairs. Neither
posterior concentration nor a plausible explanation should be described as
verified physical causation. The existing random and single-trace comparisons
are limited controls, not reproductions of AutoSD or Getafix.

The subsequent [pre-observation prediction analysis](../results/diagnosis-operator-factorial-v1-20261112/predictive-scores-001.md)
reconstructs all 30 diagnosis observations and verifies 172 existing input
files. Updated predictions have mean negative log likelihood 1.2400 versus
1.2038 for retaining the stage's initial prior, and mean summed Brier error
0.7562 versus 0.7187; lower is better. On each branch's six later observations,
A and joint both score worse after updating than with the stage prior. Stack
has no later observations because its active stages contain one pair each.
This is an offline prediction comparison on the experiments actually chosen,
not a new controller comparison or an independently sampled calibration set.
It provides no evidence that posterior updating improved outcome predictions
in this small study and does not identify a unique reason for failed transfer.
The analysis consumes zero additional model or native execution attempts.

### Additional frozen-V3 rejection inspection, 2026-11-13

A [static cross-check of proposal 023](../results/skill-group-continual-v3-20261113/rejection-023-static-crosscheck.md)
compiles the same two submitted candidates across six source programs and two
fixed version choices. The frozen V3 compiler accepts 14/24 combinations; the
already implemented corrected compiler accepts 24/24 with the native candidate
checker unchanged. The archive includes the settled rejected request and its
21,729 recorded tokens. These are compilation counts, not success rates. They
provide another concrete reason to separate validation restrictions from model
proposal quality when interpreting V3. No running study, rejected attempt,
budget or selection is changed, and no additional model or native execution
attempt is consumed.
