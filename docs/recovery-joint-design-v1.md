# Joint recovery behavior and applicability: implementation design

Status: prototype components, not a frozen experimental protocol and not an
evaluated new algorithm. The completed historical study, completed fixed candidate
bank, checkpoint coverage diagnostic and frozen independent-search protocol keep
their existing implementations and budgets.

## Learning object

Hold base action edits and checkpoint layout fixed, initially using the strongest
historical `actions_simple` base. For each recovery body, learn a separate
applicability function from paired whole-continuation outcomes. A model proposal
can replace actual recovery behavior, including multiple motions, gripper actions
and observations. It cannot rewrite the source continuation or the evaluator.

The first implementation uses a small cluster-balanced regression tree as the
applicability learner. Trees, counterfactual labels and generated robot recovery
code are existing mechanisms, not claimed new contributions. The research
hypothesis concerns the joint update loop and transfer beyond a fixed behavior
library; [the novelty audit](recovery-discovery-novelty-audit-v1.md) defines the
necessary competing mechanisms.

## Native-compatible compilation

`repro/recovery_joint/compiler.py` changes only a candidate's recovery body and
monitor expression. Source action edits, statement sequence, continuation and
checkpoint layout are unchanged. Both fixed and learned triggers use the
existing fixed-check transport and pay for a fresh state query at every available
checked boundary. This prototype therefore does not promise fewer observations
or lower latency from avoiding checks.

The applicability model reads eight public quantities: reached status, fraction
of the action cap consumed, residual distance in action units, jaw command,
cached holding state, cache age, remaining physical budget and arm count. Task
names, seeds, absolute coordinates and checkpoint indices are absent from its
features. The native ninth feature, whether the last action was a gripper action,
is intentionally omitted because the existing monitor arguments do not expose
an equivalent value. Its removal is explicit rather than approximated.

Tree predicates compile into the existing monitor expression. Cache age is
reconstructed from the cached state's remaining steps minus the current budget;
the current fresh observation and the checkpoint occur at the same physical
step. Tests compare the compiled predicate and tree predictor. The
[native preflight audit](../results/recovery-joint-runtime-preflight-v1-20261115/final-audit.json)
passes on the specified single-arm and dual-arm trajectories; arbitrary fitted
predicates and generated bodies still need their own empirical validation.

Generated recovery code uses public local context, relative geometry and native
budget checks. Identity/private fields, evaluator success flags and source-global
variables are rejected. The existing candidate validator and native runtime
remain responsible for additional code constraints. This is not a proof that
all accepted programs generalize or that Python has been completely sandboxed.

## Training labels must describe the body being fitted

For each exact recovery body, use a compiled training candidate whose monitor
is literally `True`. At a sampled reachable checkpoint, perform one fresh-state
`check`, invoking that body, then run the remaining source with no further
interventions. Compare with the same candidate under no interventions, preserving
the exact initial state and physical prefix. Account for the full prefix, repair,
suffix, observation queries and every failed attempt.

Labels bind the exact body digest, `action=check`, `probe_monitor=True` and
`continuation_policy=none`. The learner rejects mixed-body labels, direct-repair
labels using stale state, or labels gated by an older monitor. In particular,
the completed historical coverage bank cannot simply be relabelled as training
data for a new body's unconditional behavior: it retains the historical monitor.
It diagnoses missed opportunities and informs the next acquisition protocol.

Each scene cluster receives equal total fitting weight regardless of how many
checkpoints were sampled. Tree leaves require support from multiple clusters;
out-of-support inputs abstain from recovery. These are empirical modeling
choices and must be applied equally to fixed-library and generated-body arms.
They do not establish a safety or statistical coverage guarantee.

## Joint loop to implement and evaluate

1. Acquire paired point/body trials on a small, prespecified development split.
   Cover reachable sites before treating an absence of positive labels as an
   inability of the available behavior to recover.
2. Fit each body's applicability and validate its repeated use in full episodes
   on separate calibration scenes. Single-intervention benefits need not add up
   when multiple repairs share a 50-step horizon.
3. Give the generator the exact body, source suffix, paired outcomes and costs,
   distinguishing uncovered states, harmful applicability and states where all
   tested bodies fail. Generate new physical behavior for the latter, while
   retaining the fixed base action/layout contract.
4. Pay for new labels for every changed body, refit applicability and repeat
   within a common discovery budget. Freeze winners before withheld evaluation.

Required arms are simple recovery, fixed recovery library with learned
applicability, generated bodies with fixed applicability, jointly generated
bodies with learned applicability, and budget-matched unguided resampling.
Use common body-learning components for the fixed-library comparator. Report
all paid discovery, calibration and deployment cost, not just winning candidates.

`repro/recovery_joint/portfolio.py` now compiles a common state-dependent selector
for one to four bodies. Each has its own bound effect model. It chooses the
highest positive supported estimate, breaking exact ties by identifier order;
otherwise it continues the original program. The fixed-library comparator can
therefore choose different recoveries in different states rather than being
limited to one global winner. Both library types use this same selector. Three
checks cover state-dependent choices, body/model mismatch, abstention/ties and
compilation against a real parent without source-suffix changes. No learned
portfolio has yet been evaluated in native episodes.

The body proposer, effect-tree learner, compiler and paired-label contract are
implemented. The label extractor checks the compiled unconditional monitor and
the actual control/probe policies before binding a label to its body. A
[four-episode native preflight](recovery-joint-runtime-preflight-v1.md) is prepared
and frozen, using explicitly synthetic training labels to test equivalent
predicates and a multi-action body. It is not an algorithm benchmark.

The paid collection/deployment engine is implemented: it compiles a body before
execution, runs paired unmonitored controls, covers all reachable eligible
checkpoints, fits only complete valid evidence and separately evaluates repeated
deployment. Its two plan checks retain successful controls and low-budget points
while rejecting missing/invalid control coverage. It has not yet collected a
new body's training bank.

A separate generation-ledger auditor reconstructs provider responses, validation
and token/call costs, including failed requests. Two fake-provider tests verify
cost reconstruction, tamper rejection and charging failures without retries;
these tests make no real model requests.

The [initial Astra proposal stage](recovery-joint-initial-proposals-v1.md) is
completed and [audited](recovery-joint-initial-proposals-findings-20261115.md): one request, two proposed bodies, all nine historical
development cases and all 39 single-check labels. It explicitly preserves their
old-monitor scope and contains no withheld outcome. Its generation cost must
remain attached if later pilots reuse the bodies. Both bodies compile on the
three training parents; the request reports 36,261 tokens and no new native
execution. Their actual effectiveness remains untested.

The first exact-body [pilot runner and study auditor](recovery-joint-pilot-v1.md)
are implemented. They collect each of the four bodies' unconditional effects,
fit body-specific models, select the fixed-trigger comparator on separate
calibration scenes, freeze all six deployment plans, and audit 66-case
cross-program screening. Four checks cover split isolation, invalid-training
fallback, calibration selection and observed native trigger parity. This pilot
reuses the two initial proposals and does not implement further model-guided
updates; no pilot effect result is available yet.

The complete iterative joint-loop orchestrator, independently repeated learned
controller results and completed transfer study remain outstanding. The native
preflight has completed and passed its [full audit](../results/recovery-joint-runtime-preflight-v1-20261115/final-audit.json):
four valid native episodes, 188 physical steps, 62 queries and zero model calls.
Paired fixed/compiled predicates have identical physical actions, final states,
initial states and query counts. All 18 observed predicate events agree with
the feature predictor; both true and false branches occur, and a two-step
recovery executes. All four task episodes fail under the deliberately limited
test body; passing concerns implementation equivalence, not task performance.
The three independent searches already frozen elsewhere remain a separate
test of the earlier search pipeline and must not be called repetitions of this
new joint method.

The next-refinement feedback builder is now implemented separately in
`repro/recovery_joint/feedback.py`. It exports the unchanged initial library and
source/API context to both matched and no-new-feedback views. Only the matched
view receives development sites, exact-body paired outcomes, invalid attempts,
physical intervention records and fitted applicability. It reconstructs the
completed pilot audit before exporting; calibration and screening outcomes are
excluded. This is a builder, not an executed refinement or a complete joint loop.

Repeated field names are encoded as shared table layouts, preserving every row,
failure, cost and numeric value. Request construction verifies exact round-trip
equality and fails if the complete request still exceeds the provider cap; it
does not select favorable cases. Five checks cover information isolation,
body/model binding, held-out rejection, lossless compaction and oversize failure.
No model call has been made with this new feedback interface.
