# Coverage of the original three research proposals

This audit separates implemented and exercised mechanisms from demonstrated
benefits. All main-study complete audits and analyses are now available, including
continual V4; full raw evidence is committed. The current source files,
reconstruction reports and failed attempts are the evidence below. These checks
close the bounded research attempts, not the claim of a new general algorithm.

## Shared execution and comparison requirements

| Requirement | Current evidence | Assessment |
|---|---|---|
| Preserve native PyRUA execution, persistent Python state, robot API and task horizon | [Native continuation](../repro/monitor_factorial/episode.py), [all-task preflight](../results/program-learning-preflight-v1-20261112/final-audit.json), [reachability preflight](../results/skill-reachability-preflight-v1-20261113/final-audit.json) | Native execution exercised. Offline reexecution and online interleaving are reported separately; offline deployment is not an online-agent reproduction. |
| A, B, independent stack and joint comparisons | [Diagnosis](../results/diagnosis-operator-factorial-v1-20261112/final-analysis.md), [adaptive monitor](../results/adaptive-monitor-factorial-v1-20261112/final-analysis.md), [skill V3](../results/skill-group-factorial-v3-20261113/calibration-closure-analysis-001.md), [skill V4](../results/skill-group-factorial-v4-20261113/calibration-closure-analysis-001.md), [skill V5](../results/skill-group-factorial-v5-20261113/calibration-closure-analysis-001.md) | Complete paired factorial comparisons exist for all three proposals, including the later skill revisions. Continual V2–V4 also have complete checkpoint analyses. |
| Ten tasks with ten clean scenes, plus declared perturbations | Frozen manifests and the three linked analyses | Each factorial arm has 100 clean cases. Disturbance evaluations cover six manipulation tasks. Camera fallback is separated from learned repair transfer. |
| Development, selection/calibration and evaluation separation | Proposal-view and matrix reconstruction in the complete study audits | Learner-held-out sources/tasks and seeds are declared. Historical researcher exposure and reused revision banks remain limitations. |
| Charge model, development, validation and failed attempts | [33-root cost index](../results/program-learning-costs-v1-20261113/campaign-cost-index-002.md); [historical source costs](../results/program-learning-costs-v1-20261113/historical-source-costs-001.md) | Research: 38,570 physical attempts and 462 model requests; 10 unknown-token attempts retained. Historical construction of the three source banks is separately reconciled to 30 native episodes and 1,351,230 tokens, counted once across reuse. Common ceilings do not imply equal realized spending. |
| Publish code, frozen protocols, raw evidence and results | Repository reports and raw run directories; [final raw-tree verification](../results/skill-group-continual-v4-20261113/raw-publication-verification-001.json) | All main-study raw evidence is committed, including the final 190,967 new V4 files. Earlier prefixes remain historical artifacts. |

## 1. Active diagnosis and transferable program repair

| Proposed mechanism | Inspected implementation and execution evidence | Finding |
|---|---|---|
| Competing falsifiable hypotheses and executable local interventions | [Prediction contract](../repro/diagnosis_operator/proposal.py), [complete reconstruction](../results/diagnosis-operator-factorial-v1-20261112/final-audit.json) | Predictions cover paired native-success outcomes for executable operators, including an explicit other-cause hypothesis. Predictions are subjective likelihoods, not ground-truth cause labels. |
| Select experiments by distinguishability per cost | `information_gain` and `choose` in [ActiveDiagnosis](../repro/program_learning/active.py); audited selection records | Expected entropy reduction divided by predicted paired cost is implemented and exercised. This is a standard acquisition mechanism, not itself a new contribution. |
| Aggregate noisy evidence and stop diagnosis | `observe` and `stopping` in the same source; [stage analysis](../results/diagnosis-operator-factorial-v1-20261112/learning-stage-analysis-001.md) | Bayesian updates and stop flags execute. The frozen minimum equals the per-stage maximum for A/joint, so zero scheduled pairs are saved; stopping efficiency is untested by this schedule. |
| Match roles and apply executable repair operators | [Operator compiler](../repro/operator_learning/edits.py), [proposal grammar](../repro/operator_learning/proposal.py), complete reconstruction | Learned operators bind AST roles, enforce capture predicates and preserve unmatched keyword arguments. The main study grammar is local call-expression rewriting. Arbitrary statement insertion or dependency-wide stale-variable propagation is not established by these experiments. |
| Induction, mutation, merge and two-way A/B coupling | [Evolution contract](../repro/diagnosis_operator/proposal.py), [factorial runner](../scripts/run_diagnosis_operator_factorial.py), audited ancestry and branch-specific views | Eighteen new operator ancestries and active/passive feedback paths are reconstructed. Broader standalone AST template utilities are not counted as exercised main-study functionality. |
| Transfer beyond development and outperform direct experience reuse | [Repair/retrieval controls](../results/repair-transfer-controls-v2-20261112/final-analysis.md) and factorial analysis | No new-task-family success gain. B repairs four cases from another source program, matched by text/code retrieval. Joint adds no held-out success. |

The implemented bounded repair experiment tests the coupling hypothesis but
does not establish successful physical attribution or general dependency-graph
repair. Its [prediction scores](../results/diagnosis-operator-factorial-v1-20261112/predictive-scores-001.md)
also show no predictive advantage from posterior updating on the chosen trials.

## 2. Execution/monitor co-evolution and runtime resource allocation

| Proposed mechanism | Inspected implementation and execution evidence | Finding |
|---|---|---|
| Jointly propose execution, monitor and placement changes | [Adaptive engine](../repro/adaptive_monitor/engine.py), [complete audit](../results/adaptive-monitor-factorial-v1-20261112/final-audit.json) | Candidate compilation, warm allocation, counterexample acquisition, refitting and next-round feedback are exercised. A and stack have distinct frozen feedback schedules. |
| Search realizable failures, missed alarms and harmful/unnecessary interventions | [Acquisition](../repro/adaptive_monitor/acquisition.py), [paired evidence](../repro/adaptive_monitor/evidence.py) | Search uses a finite physical attenuation family and cost-aware kernel exploration. Silence and unnecessary intervention are episode-level paired metrics, not event-level failure-cause labels. |
| Independent success evaluation and quality/cost selection | Native task outcome; `fitness` and `archive` in [learning](../repro/monitor_factorial/learning.py) | Proposals cannot redefine the simulator success predicate. Completion/regression/utility ranking and a nondominated archive are implemented. |
| Choose continue, check, refresh, repair or model inference using learned value | [Learning](../repro/monitor_factorial/learning.py), [transport](../repro/monitor_factorial/transport.py), native intervention traces | Paired continuation values, support restrictions and explicit runtime budgets are exercised. The selected joint candidate ultimately deploys fixed checks after calibration fallback. |
| Separate risk calibration | [Calibration selector](../repro/adaptive_monitor/selection.py), [mechanism reconstruction](../results/adaptive-monitor-factorial-v1-20261112/mechanism-report-001.md) | Unknown risk evidence rejects all three learned joint thresholds. This is a real negative deployment result; a fitted allocator is not a successfully deployed allocator. |
| Improve reliability/cost over fixed monitoring and replanning | Complete 13-arm analysis | Joint 180/220 versus random search 210/220. Joint matches A/B/stack/threshold/periodic physical trajectories while incurring different query costs. No extra joint benefit is demonstrated. |

The API documentation pilot is an additional engineering comparison, not a
replacement for this failed joint-advantage test. Its higher token cost and
limited task-family scope remain explicit.

## 3. Skill structure and conditional version selection

| Proposed mechanism | Inspected implementation and execution evidence | Finding |
|---|---|---|
| Change skill boundaries and parameterize shared action interfaces | [Group compiler](../repro/skill_groups/compiler.py), [reachable proposal validation](../repro/skill_group_reachable/proposal.py), native preflights | Learned cut expressions group inline source statements; canonical argument roles and local group memory preserve execution scope. This is bounded grouping and wrapper-body search, not unrestricted hierarchical function discovery. |
| Use failure/repair evidence, reuse, locality and validation cost | [Structure metrics and selection](../repro/skill_group_learning_v3/evidence.py), [joint feedback](../repro/skill_group_reachable/search.py), completed V3 audit | Native paired group probes and outcomes inform proposals and selection. Compressed emitted bytes are a surrogate; structural terms come after task success and runtime utility in a lexicographic ranking. |
| Retain competing versions and select by observable applicability | [Version router](../repro/skill_groups/routing.py), [version checks](../repro/skill_groups/versions.py), actual body-execution counts | Scene-weighted utility models use public features and abstain outside support; task IDs and group hashes are not routing features. V3 and V4 joint use no learned body during final evaluation. V4 A executes learned bodies in 150 episodes and uses 60 fewer queries than the fixed seed, with the same 165/220 completion. All savings occur in BiPegTransfer, a trained task with a new source; learner-new tasks show no additional completion or cost benefit. This does not establish a routing benefit. |
| Prevent regressions while accumulating knowledge over task orders | [Continual update and acceptance](../repro/skill_group_reachable/continual.py), [complete V2 checkpoints](../results/skill-group-continual-v2-20261113/final-analysis.md), [complete V3 checkpoints](../results/skill-group-continual-v3-20261113/calibration-closure-analysis-001.md) | Three orders, three methods and 27 checkpoints are evaluated in each version. V2 and V3 stay at 140/160 without future-task repairs. V3 retains the original plan at every checkpoint: 24 stages record no eligible improved development candidate, and three reject same-completion, higher-cost calibration candidates. Preserving old performance does not prove accumulation. V4 also passes its complete audit and keeps all 27 original plans: 25 stages have no eligible improved development candidate, and two single-version candidates are rejected at calibration with unchanged completion and higher cost. See the [V4 rejection reconstruction](../results/skill-group-continual-v4-20261113/rejection-explanation-001.md). |
| Beat fixed/atomic boundaries and single-version replacement | Skill factorial and continual controls | Completed factorial V3, V4 and V5 have no joint routing benefit. Factorial V5 has eight valid proposals and no invalid executions, yet joint still deploys the original fallback. Continual V2, V3 and V4 accept no update across their respective 27 checkpoints. All three now have complete audits; none demonstrates skill accumulation. |

The evidence supports reporting these as bounded, reproducible research
attempts with negative joint findings. Claims of a new general algorithm,
improved causal diagnosis, reliable runtime risk control, or continual skill
accumulation require additional positive evidence and comparison; none follows
from implementation complexity, a passing audit or stable baseline scores.

## Completion evidence and scope

The research request is to try all three mechanisms and their specified
comparisons; it does not assume a positive result. The final closure evidence is:

1. [Continual V4 reconstruction and analysis](../results/skill-group-continual-v4-20261113/calibration-closure-analysis-002.md), with the separate [analysis-dispatch failure preserved](../results/skill-group-continual-v4-20261113/analysis-dispatch-amendment-001.md).
2. [Full V4 raw publication verification](../results/skill-group-continual-v4-20261113/raw-publication-verification-001.json), binding the committed tree to byte comparisons and credential checks.
3. [All nine main/API audits reconciled to the cost ledger](../results/program-learning-costs-v1-20261113/complete-main-cost-binding-001.md), retaining unknown usage and separate historical source-bank costs.
4. The source-and-evidence tables above, which distinguish exercised mechanisms,
   unsupported benefits and implementation limits. Negative outcomes do not
   replace evidence that a mechanism was exercised.

The bounded operator grammar, finite counterexample family and inline skill
grouping above define the implemented experiments. Their results do not settle
the broader questions of dependency-wide repair, open-ended perturbation search
or unrestricted hierarchical skill discovery. Likewise, equal budget ceilings
and different realized expenditure do not establish equal-spend superiority.
