# Three program-learning studies on PyRUA

User authorization: attempt **all three** proposed A+B methods. This workplan
keeps that scope; infrastructure, unit tests, or one successful repair do not
constitute completion. The existing effect-recovery study stays frozen.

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

## Current state

Only the historical baseline is complete. New mechanisms and all three study
comparisons remain pending. Track executable evidence in subsequent progress
entries; this document is a workplan, not an experiment result.
