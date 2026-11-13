# Sequential task batches and retained native skill versions

The latest [complete V3 learning-stage reconstruction](../results/skill-group-continual-v3-20261113/complete-learning-summary-003.md)
passes for all 27 checkpoints, 1,360 learning executions and 27 model requests.
No update was accepted. Three development-selected candidates matched incumbent
calibration success but cost more; all checkpoint plans remain original fallback.
The separate reachability-aware V4 experiment is running. V3's remaining compiler
restrictions and rejected proposals are documented in the linked report; the
complete checkpoint evaluations and final continual-learning analysis are still pending.

The [corrective V3 protocol](../runs/skill-group-continual-v3-20261113/manifest.json)
is frozen after complete native compiler validation. It corrects the empty-suite
compiler defect and the conflicting fixed-structure proposal contract, and gives
new candidate IDs request-specific namespaces. The prior
[V2 protocol](../runs/skill-group-continual-v2-20261113/manifest.json) and its
ongoing executions remain unchanged. V3 starts fresh libraries rather than
borrowing learned candidates, competence data or calibration/evaluation outcomes.
It reuses the same task orders and scene banks for paired corrective research;
this is not independently fresh confirmation. The separate eight-arm factorial
still supplies A/B/stack/joint comparisons.

V1 was published but never executed. V2 changes acquisition only: each version
first excludes groups whose public method/structure makes its guard provably
false, then selects separated eligible sites. Unknown argument, memory and state
conditions remain possible. This follows the exposed-development zero-application
finding documented in the [matched-budget coverage diagnostic](skill-probe-coverage-v1.md).
Neither its learned candidates nor its outcomes initialize the new libraries.
Potential guard feasibility is not proof of actual body execution or benefit.

Three two-task batches are rotated across three arrival positions:

| Batch | Programs |
|---|---|
| A | NeedleReach, NeedlePick |
| B | GauzeRetrieve, PegTransfer |
| C | NeedleRegrasp, BiPegTransfer |

The orders are A→B→C, B→C→A and C→A→B. These are three batch-order experiments,
not six individual-task stages. Every manipulation task appears early, middle,
and late once. The four camera tasks remain explicit original-code fallback.

Each order runs three independent methods:

| Method | Boundaries | Active versions |
|---|---|---|
| Joint | Learned | Up to four, conditionally selected |
| Fixed | Four-statement groups | Up to four, conditionally selected |
| Single | Learned | Exactly one; inactive bodies removed |

Each method gets one Astra request for two candidates at every stage. Multi-version
proposals must retain at least one exact current version. Retired version and old
candidate identifiers cannot be repurposed. The single-version projection has
explicit ancestry and is executed during validation; it does not keep an unseen
library behind a nominal single-version label.

Each candidate is remeasured on the complete seen development prefix. Two separated
group interventions per scene/version cover early and late structurally possible groups. All
interventions rerun complete native episodes, compare the pre-intervention physical
prefix and pay their full costs. Old competence samples are not silently reused
after a boundary change. A small development bank has two scene clusters per task;
the ten-seed coverage belongs to the independent checkpoint evaluations.

Updates pass a fresh per-stage paired scene screen against the incumbent. They
must preserve observed old-task successes and improve total completion or runtime
utility. Unknown cost or invalid reference execution rejects an update. This is
an empirical selection rule, not a population safety guarantee. Future task code,
calibration outcomes and test results are excluded from model views; tests also
reject adding a future task to an otherwise valid development view.

All **27 checkpoint plans freeze before the first evaluation**. Earlier saved
checkpoints are evaluated after training, which prevents evaluation feedback from
guiding later stages. Every checkpoint receives **10 tasks × 10 clean scenes +
6 manipulation tasks × 10 strong scenes = 160 cases**. This supplies old-task
regressions, new-task gains and forward transfer on the same paired scene bank.
Repeated checkpoints and shared scenes are correlated, not additional independent
task samples.

The enumerated maximum is **11,008 native executions and 27 new Astra requests**;
11,200 executions is the hard ceiling. Failed calls keep their slots. A compatible
ledger supports five-digit rollout identifiers and atomic threaded allocation.
The initial original evaluation is physically run once and disclosed as shared.
Historical source-generation and compiler/factorial research costs remain separate.

Nine focused tests cover ordering balance, future-task isolation, retained identity,
single-version projection, old-task regressions, unknown costs, immutable five-digit
settlement and concurrent claim allocation. The
[V2 runner](../scripts/run_skill_group_continual_v2.py),
[execution snapshot auditor](../scripts/audit_skill_group_continual_v2_snapshot.py),
[complete reconstruction auditor](../scripts/report_skill_group_continual_v2.py),
and [paired analysis](../scripts/analyze_skill_group_continual.py) are available.
Twelve V2 mechanism/audit tests and four analysis tests pass. The analysis
separates old/new/future tasks, measures backward changes against each task's
post-arrival checkpoint, compares joint with fixed/single controls, and retains
failed executions and rejected calls in costs. None of this establishes learning
benefit before the physical study and final audits finish.

## First completed prefix: no accepted update

The immutable [first prefix audit](../results/skill-group-continual-v2-20261113/learning-prefix-audit-001.json)
reconstructs order 0 / joint stages 0 and 1: **64 native executions, zero invalid
executions, two model requests and 37,967 known tokens**. The published raw prefix
contains the corresponding programs, traces, proposals, selection records and
paid receipts. Its snapshot includes the third model claim as pending; this is
the historical audit cutoff, not a statement about the current live process.

At stage 0, both proposed structures execute their new skill bodies. Both retain
4/4 development completion, but runtime utility falls from 3.495 for the original
to 3.415 and 3.375. The selection rule therefore retains the original program.
At stage 1, the proposal reuses a reserved candidate identifier and is rejected
before physical acquisition. Its 20,112 tokens remain charged and the rejection
is fed into the next stage under the frozen protocol.

These two checkpoints establish neither an accepted skill update nor continual
learning benefit. Later stages and the independent checkpoint evaluation are
outside this published snapshot. The [prefix auditor](../scripts/audit_skill_group_continual_prefix.py)
reconstructs completed learning stages without representing a live prefix as a
finished evaluation.

The later [six-checkpoint prefix audit](../results/skill-group-continual-v2-20261113/learning-prefix-audit-003.json)
reconstructs all three joint stages and all three fixed-boundary stages in the
first arrival order: **64 valid native executions and six model requests /
122,007 tokens**, with no accepted update. Five requests were rejected: one
reused candidate ID, one invalid public return field, two changes to the fixed
structure, and the empty-suite compiler defect described below. These are
proposal/compilation outcomes, not five failed physical trials. The fixed branch
has not acquired valid candidate execution evidence in this prefix, so this
snapshot cannot establish a fair joint-versus-fixed learning comparison.

Audit attempt 002 is retained as a failed audit invocation: it ran under Windows
Python rather than the frozen native WSL environment and stopped at the
implementation/environment identity check. Attempt 003 ran in the required WSL
environment and passed without changing frozen sources or experiment artifacts.

## Compiler rejection diagnosis

Order 0 / fixed stage 1 exposes a compiler defect: specializing a method removes
the only nested statement from a still-live `if` body. The original generated
version parses correctly, but the emitted prelude contains an empty required
suite. This rejection is infrastructure failure, not physical skill failure.

The [static replay](../results/skill-group-continual-v2-20261113/empty-suite-diagnostic-001.json)
uses the exact rejected response, two candidates, four parent programs and two
fixed-version choices per candidate: the frozen compiler passes 10/16 native
validation combinations; a separate
[suite-preserving compiler](../repro/skill_group_suites/compiler.py) passes 16/16.
It inserts `pass` only into emptied required bodies and preserves the enclosing
condition or iterator, including its side effects and exceptions. Seven new
differential tests and the existing specialization/constant-folding tests pass
in the native WSL environment. The full-dispatch test compares the generic and
revised generated runtimes, including state-query counts, skill memory, public
return values, execution logs and partial progress through a native exception.
No new model request or physical episode was used.

The revised compiler is not substituted into any frozen study. The original
rejection and model costs remain intact; passing compilation alone does not
establish execution correctness, learning benefit or transfer. Before use in a
new physical study, the compiler revision needs its own frozen implementation
and native execution validation.

The [native compiler validation protocol](../runs/skill-suite-preflight-v1-20261113/manifest.json)
has completed all 90 executions and [passed full audit](../results/skill-suite-preflight-v1-20261113/final-audit.json): ten tasks × three original source programs × three
arms (unmodified, generic compiler, revised specialized compiler). Both compiled
arms execute the exact same stateful identity fixture. Its nested method and
constant branches reproduce the old syntax defect in 24/30 source programs.
Acceptance requires exact actions and final states against the original and
matching queries, dispatch events and memory traces between the compiled arms.
The first three programs form a stop-on-failure gate. This is compiler validation,
with zero model requests, and does not count as another skill-learning benchmark.
The [runner](../scripts/run_skill_suite_preflight.py) and
[full reconstruction auditor](../scripts/report_skill_suite_preflight.py) retain
all execution costs and invalid attempts. All three arms complete 30/30 cases
with 2,087 native steps each. Generic and revised compilation each execute and
return 127 skill-body calls, with matching memory traces. Both use 210 state
queries versus the original's 128. Full cost is 90 valid executions, 6,261 native
steps, 548 queries and zero model calls; see the [result table](../results/skill-suite-preflight-v1-20261113/report.md).

## Fixed-structure proposal contract

The frozen generic tool description asks for “Two different group structures”,
while fixed controls require both proposals to use exactly one supplied structure.
That inconsistency is a proposal-interface defect; the observed fixed-structure
rejections alone do not prove it is their sole cause. A separate
[branch-specific contract](../repro/skill_group_contracts/proposal.py) removes the
conflicting description and restricts all three structure fields with single-value
enums in fixed/atomic controls. Open structure search retains all original
structure dimensions. The local validation gate still rejects a wrong structure
without rewriting it; identifier constraints also match the existing validator.
Five contract tests pass, including request-specific candidate ID prefixes that
exclude earlier-round IDs without rewriting any submitted candidate. Existing
version identities and ancestry rules remain enforced.

The separate [corrective learning implementation](../repro/skill_group_revision/continual.py)
now connects these contracts to actual proposal construction and uses the
suite-preserving compiler for validation and acquisition. The
[factorial search implementation](../repro/skill_group_revision/search.py) uses
the same corrections while keeping A feedback separate from learned routing and
joint feedback. Twenty-one contract, request-construction, search and continual
tests pass in the native WSL environment. The requests carry their exact
branch-specific schema, and wrong-namespace responses are rejected before
compilation. A separate [corrective V3 runner](../scripts/run_skill_group_continual_v3.py)
imports this revision and refuses preparation without the complete compiler
audit and matching source/result hashes. Its three prerequisite tests pass; the
real audited evidence also passes that gate. The V3 protocol is now prepared.
Its [execution auditor](../scripts/audit_skill_group_continual_v3_snapshot.py),
[learning reconstruction](../scripts/audit_skill_group_revision_learning.py),
[full study auditor](../scripts/report_skill_group_continual_v3.py) and
[prefix auditor](../scripts/audit_skill_group_continual_v3_prefix.py) bind each
request to its declared order, branch, stage and exact tool schema. Nine audit
tests and four paired-analysis tests pass; the final analysis explicitly supports
V1/V2/V3 and rejects unknown study schemas. Prior frozen sources and prompts are
unchanged. Improved proposal yield and continual learning benefit remain untested
until V3 executions and their audits complete.

## Corrective V3: first completed learning stage

The [first V3 prefix audit](../results/skill-group-continual-v3-20261113/learning-prefix-audit-001.json)
reconstructs order 0 / joint / stage 0, including the exact request-specific
proposal contract, candidate execution, competence fitting and incumbent
selection. It verifies 68 native attempts (12 shared initial development cases
and 28 acquisition/validation executions per candidate), one Astra request and
17,836 tokens. There are zero infrastructure-invalid executions. One subsequent
model request was pending at the snapshot boundary; its outcome is outside this
audit. This is a learning-prefix result, not a completed continual benchmark.

| First-stage plan | Development completion | Runtime resource cost | Utility |
|---|---:|---:|---:|
| Original incumbent | 4/4 | 0.505 | 3.495 |
| Learned contact-chain candidate | 4/4 | 0.585 | 3.415 |
| Learned local-route candidate | 4/4 | 0.625 | 3.375 |

These are paired development cases from two source programs, not independent
transfer results. The resource cost is the protocol's normalized runtime score,
not dollars or full development cost. Neither learned plan improves completion
or utility, so the frozen acceptance rule retains the original program and does
not trigger calibration. The two candidates' probes record 12 and 2 actual
skill-body calls, respectively; zero paired control-episode improvements were
observed. The first valid proposal establishes that the revised interface can
feed real acquisition, not that proposal yield or learning performance improved.

The local-route candidate also contains a failed fixed version,
`local_empty_transit`: all four fixed-version executions fail with zero physical
steps. Its applicability expression indexes the feature vector as a dictionary
(`features['holding']`), producing `TypeError: list indices must be integers or
slices, not str`. The recorded native tool messages preserve that error, including
downstream undefined-variable errors in the longer program. These are generated
program failures and remain in the denominator and cost ledger; a valid execution
record does not mean the generated code succeeded. Although the replayed program
contains a historical success message, the independent environment evaluator
correctly records failure. The learned router avoids those four regressions in
its development evaluation but still costs more than the original incumbent.

The original V2 run, V3/V4 factorial studies and expanded monitor study remain
unchanged. This prefix provides no evidence of reduced forgetting, cross-task
transfer or superiority of joint learning; those require the pending complete
comparisons and task-order evaluations.

## Frozen V2: thirteen-stage reconstruction

The [fourth V2 prefix audit](../results/skill-group-continual-v2-20261113/learning-prefix-audit-004.json)
passes and reconstructs all nine stages of order 0, all three joint stages of
order 1, and order 1 / fixed / stage 0. None accepts an update. These completed
stages account for 168 native executions and 13 model requests (260,356 tokens).
The wider execution snapshot verifies 202 native executions, zero invalid
execution records, and 14 requests totaling 281,865 known tokens, with no unknown
token usage. Its additional 34 native executions and one request belong to the
unfinished order 1 / fixed / stage 1; they are paid and verified but do not have
a reconstructed stage-selection outcome in this audit.

| Outcome among the 13 reconstructed stages | Count |
|---|---:|
| Valid proposal and completed candidate acquisition, original retained | 3 |
| Public result-field validation rejection | 4 |
| Fixed-boundary control changed its required structure | 3 |
| Historical candidate identifier reused | 2 |
| Empty-suite compiler defect | 1 |

The three valid stages are order 0 / joint / stage 0, order 0 / single / stage 0,
and order 1 / joint / stage 0. For the latter, the original and both learned
candidate plans complete 3/4 development cases. Runtime resource costs are
0.905, 1.065 and 1.145, respectively, so retaining the original is consistent
with the frozen objective. Each candidate also has a fixed version that
regresses one original success; those failures remain in acquisition evidence.
No accepted update means this prefix cannot demonstrate continual improvement
or reduced forgetting. Nor is preserving the original a learned retention gain.

The fixed branch has no valid completed acquisition stage in this prefix,
although its next proposal is valid and has begun physical evaluation. Therefore
these counts do not establish joint-versus-fixed superiority. The compiler and
proposal-interface defects, public-field validation rejections, and valid but
unhelpful candidates are reported separately. The original frozen study and its
full costs remain preserved; the corrective V3's first-stage validity is not a
matched statistical estimate of an improved proposal success rate.

## Unreachable-field rejection: static diagnosis

V3 order 0 / joint / stage 2 is rejected with `not a public Move field:
jaws_blocked`. Inspection of the exact response shows that its `move_to` branch
ends with an unconditional return; the jaw-field read follows that branch and
belongs to the gripper path. Method specialization leaves the now-unreachable
tail in the emitted move function, and the native static checker still examines
its field access. The error message alone is therefore insufficient to classify
this rejection as a model API mistake.

The [static counterfactual diagnostic](../results/skill-group-continual-v3-20261113/unreachable-field-diagnostic-001.json)
checks the affected candidate on all six seen source programs, under both fixed
version policies. It replaces only `result.jaws_blocked` reads after a direct,
unconditional outer-function return in specialized move functions. Every
statement and local binding remains present: simply deleting unreachable
assignments could change Python's earlier local-variable behavior.

The frozen code passes 0/12 native validation combinations; the narrow
counterfactual passes 8/12. These eight cover the four single-arm source programs.
The remaining four dual-arm combinations still reject `MovePair.jaws_blocked`.
The submitted applicability guard allows only `move_to` or `set_gripper`;
the existing conservative guard interpreter returns false for `move_to_both`
even when all other inputs are unknown. That supplies a separate guard-reachability
diagnosis, but the diagnostic does not modify guards or claim to have resolved
the remaining validation failures.

Five focused tests check return values and event order, preservation of
unreachable lexical bindings, and retention of reachable, conditionally reached,
nested-scope and unrelated field accesses. The replay uses zero new model calls
and zero native episodes. No experiment source, submission, rejection or cost
is replaced, and the candidate has not been physically evaluated. A general
compiler correction still requires its own validation before another learning
study; this evidence establishes a concrete static false positive, not a skill
performance improvement. Other field-rejection cases require individual diagnosis
before assigning them to model error versus analysis limitations.

## Reachability-aware compiler: frozen validation protocol

A separate `repro/skill_group_reachability` namespace now removes unreachable
tails after guaranteed exits and omits version bodies behind provably false
method guards. It retains guard evaluation, exceptions, selected-version
short-circuiting, and Python lexical bindings. Native field validation remains
unchanged. Fifteen focused tests passed under the native WSL Python environment,
including local and closure binding, conditional returns, loop exits, guard
exceptions, paired-call fallback, memory, and dispatch behavior.

The [exact-response static replay](../results/skill-group-continual-v3-20261113/reachability-static-replay-001.json)
covers both submitted candidates, six seen programs and two fixed versions each:
the frozen suite compiler passes 12/24 combinations and the reachability compiler
passes 24/24. This expands the earlier diagnostic's population, which covered
only the first candidate. It uses no new model calls or physical episodes and
does not establish candidate effectiveness.

The [separate native validation protocol](../runs/skill-reachability-preflight-v1-20261113/manifest.json)
is frozen at manifest `b0c996aea4fa8204bb3ab72660a22e6afc3a9a5e0121811e76fbf6a663cbb561`.
It allocates 90 native executions: ten tasks, three source programs, and three
arms (original, generic runtime, reachability-aware runtime), using scene seed
1450 and no model requests. Both compiled arms use the same identity fixture;
this fixture is distinct from the rejected Astra candidates. All 30 compiled
programs exercise unreachable-tail removal; six also exercise paired-call guard
preservation and omission of an inapplicable version body.

Acceptance requires exact actions, final states, success and step counts against
the original, plus matching queries, dispatch events and memory traces between
the two compiled arms. Both compiled arms pay their extra group-entry queries.
Three initial programs gate the remaining 27; any mismatch stops the study.
The native runner has finished all 90 paid executions, with all 30 comparison
records reporting exact parity. Each arm completes 28/30 tasks and takes 2,154
environment steps; original execution uses 128 state queries, while generic and
revised execution each use 210. The two original failures (NeedlePick source 1
and MisOrient source 2) are preserved in both compiled arms. These are compiler
validation scenes, not a learned-policy benchmark. The
[independent reconstruction audit](../results/skill-reachability-preflight-v1-20261113/final-audit.json)
now passes with `complete_parity=true`, 90 physical attempts, zero invalid
executions and zero model requests. It reconstructs 6,462 total environment
steps and 548 queries. Both compiled arms have 121 body attempts and 121 body
returns, with identical dispatch and memory traces. See the
[complete compiler report](../results/skill-reachability-preflight-v1-20261113/report.md).
The five existing learning studies retain their frozen code and original evidence.

The [full-population counterfactual](../results/skill-group-continual-v3-20261113/reachability-population-diagnostic-001.json)
also replays the exact rejected response through the original `validate_update`
entry point, preserving the seen parents, current candidate, reserved identities,
ancestry, structure and request-specific identifier prefix. The original
compiler rejects the population with `Move.jaws_blocked`; substituting only the
reachability compiler in an isolated diagnostic process passes the complete
population validation. No stored module, response, registry, decision or cost is
rewritten. This establishes that the same proposal can pass the existing
submission constraints after the compiler correction; it uses zero new model
requests or physical executions and does not establish its physical benefit.

## V3: five-stage audit and an update rejected by calibration

The [second V3 prefix audit](../results/skill-group-continual-v3-20261113/learning-prefix-audit-002.json)
passes. It reconstructs order 0 / joint stages 0–2 and order 0 / fixed stages
0–1, covering 362 physical attempts and five model requests (99,191 tokens).
The execution snapshot also verifies the next fixed-stage proposal, adding one
paid request (21,932 tokens): six requests and 121,123 tokens in the snapshot,
with zero invalid execution records, unknown token counts or pending claims.
That sixth request has no reconstructed stage outcome in this prefix.

Four reconstructed stages have valid candidate acquisition; joint stage 2 is
the unchanged reachability rejection diagnosed above. No update is accepted.
Fixed stage 1 selects `o0_fixed_s1_contact_reservo` on development: its learned
route improves 7/8 to 8/8, repairing the strong PegTransfer scene at seed 1371.
The best fixed version also reaches 8/8, so that repair is not an additional
success attributable to routing.

| Fresh stage-1 calibration | Original | Proposed learned route |
|---|---:|---:|
| Successes | 7/8 | 7/8 |
| Environment steps | 240 | 216 |
| State queries | 22 | 66 |
| Frozen runtime resource cost | 1.42 | 1.74 |
| Frozen utility | 5.58 | 5.26 |

Both policies fail the same clean PegTransfer calibration scene at seed 1422.
There are zero old-task and new-task regressions, but neither completion nor
the frozen runtime utility improves; rejection therefore follows the declared
gate. The 10% step reduction remains a measured tradeoff, not a wall-clock speed
claim or accepted continual-learning gain. All failed fixed versions, the
compiler rejection, 16 calibration executions and model costs remain included.

## V4: compiler correction in the complete continual protocol

The [V4 manifest](../runs/skill-group-continual-v4-20261113/manifest.json) is frozen
at `b3a2bd96b95b08e98f99b0771b60900811f0e949ccf20a1f69fe946d168be9e9`.
The new `repro/skill_group_reachable` learning modules match V3 byte-for-byte
apart from the two compiler imports. Request construction, candidate ancestry,
structure search, group probes, routing, selection and calibration rules remain
the same. Thirty-two request, search, retention, audit and analysis tests pass;
an additional integration test validates the unchanged exposed population
through the actual V4 validator without modifying its candidate contents.

The prerequisite is the complete audited reachability compiler validation above.
V4 starts fresh libraries, with three task-batch arrival orders and joint,
fixed-boundary and single-version branches. It retains the 12 development cases,
72 per-stage calibration cases and 160 evaluation cases. All 27 checkpoint plans
must be sealed before evaluation: 27 × 160 checkpoint executions plus 160
original executions, or 4,480 final evaluation attempts. The unchanged ceilings
are 27 new model requests and 11,200 total physical attempts; failures and
rejected proposals consume their slots.

This corrective rerun reuses the V3 scene banks. It is not fresh confirmation,
and its independently generated proposals do not constitute a paired estimate
of the compiler's causal effect on learning success. The exact-response static
diagnostics isolate the validation change. Previous learned candidates, samples
and calibration/evaluation outcomes do not initialize the new branches. Existing
V2/V3 runs and factorial studies remain frozen, and their costs are retained.

## V4: four reconstructed learning stages

The [second prefix audit](../results/skill-group-continual-v4-20261113/learning-prefix-audit-002.json)
reconstructs order 0 / joint stages 0–2 and order 0 / fixed stage 0. It verifies
412 native executions, zero invalid executions, and four model requests using
81,324 known tokens. One additional reservation was pending at snapshot start
and is excluded from these settled counts. The evaluation plan is not yet
verified by this prefix; these are development results, not final transfer or
continual-learning outcomes.

All four proposals passed acquisition validation. All eight candidates were
eligible for development selection, but every checkpoint retained the incumbent:

| Checkpoint | Incumbent successes | Candidate 0 | Candidate 1 | Resource cost: incumbent / candidate 0 / candidate 1 |
|---|---:|---:|---:|---|
| Joint stage 0 | 4/4 | 4/4 | 4/4 | 0.505 / 0.585 / 0.625 |
| Joint stage 1 | 7/8 | 7/8 | 7/8 | 1.410 / 1.650 / 1.770 |
| Joint stage 2 | 10/12 | 10/12 | 10/12 | 2.600 / 3.110 / 3.375 |
| Fixed stage 0 | 4/4 | 4/4 | 4/4 | 0.505 / 0.585 / 0.585 |

Resource cost is the protocol's weighted runtime objective, not currency or
elapsed time. All candidate selections had zero regressions against the
incumbent but greater resource cost. Stage 2 demonstrates actual alternative
structures: candidate 0 has 24 groups and 15 distinct interfaces; candidate 1
has 37 groups and three distinct interfaces. Their acquisition probes recorded
60/60 and 22/22 skill-body attempts/returns respectively. Structural reuse and
successful body execution do not establish a task-completion gain. The audit
reconstructs the negative selection decisions rather than counting rejected
candidates as learned capabilities.

The earlier, smaller snapshot below remains available for provenance. Its counts
overlap this second snapshot and must not be added to it.

## V4: first reconstructed learning stage

The [first V4 prefix audit](../results/skill-group-continual-v4-20261113/learning-prefix-audit-001.json)
passes. It reconstructs order 0 / joint / stage 0, including the exact proposal
contract, both valid candidate acquisitions, competence fitting, development
selection, version registry and paid checkpoint. This completed prefix contains
64 native executions (12 shared original cases and 24/28 candidate acquisition
attempts) and one Astra request with 18,620 tokens. No update is accepted.

| Stage-0 development policy | Successes | Frozen runtime resource cost | Frozen utility |
|---|---:|---:|---:|
| Original incumbent | 4/4 | 0.505 | 3.495 |
| Candidate 0, learned routing | 4/4 | 0.585 | 3.415 |
| Candidate 1, learned routing | 4/4 | 0.625 | 3.375 |

Both candidates pass acquisition, but their learned routes cost more than the
incumbent at the same completion count. The declared development ordering keeps
the incumbent, so no calibration proposal is deployed at this stage. One fixed
version of candidate 0 succeeds on only 3/4 cases; its failed execution and all
alternative-version validation costs remain included. The structural reuse
metrics and successful routing do not establish an improvement over the original.

The broader execution snapshot verifies 102 native executions with zero invalid
execution records and two model requests totaling 39,030 tokens. Its additional
38 executions and 20,410-token stage-1 request are settled execution evidence;
stage 1 has no reconstructed checkpoint in this audit. All 104 claims in the
snapshot are settled, with no unknown token counts. Corresponding immutable raw
evidence is published. The complete continual experiment and held-out checkpoint
evaluations remain in progress; this prefix establishes no continual-learning
or cross-task benefit.
