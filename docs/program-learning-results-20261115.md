# Three-method research: audited results

The current evidence does not establish an advantage for the proposed joint
A+B algorithms over the strongest simple controls. The three studies remain
distinct experiments with different source programs and evaluation protocols;
their scores must not be pooled into a single benchmark success rate.

The [mechanism coverage audit](program-learning-mechanism-audit-20261115.md)
maps the original proposals to exercised code and evidence. The [campaign cost
index](../results/program-learning-costs-v1-20261113/campaign-cost-index-002.md)
counts 38,570 physical attempts, 462 model requests and 4,666,073 known tokens
across 33 disjoint study roots; ten requests have unknown token usage.

The [final audit-to-cost reconciliation](../results/program-learning-costs-v1-20261113/complete-main-cost-binding-001.md)
binds all nine main/API studies to their complete audits and the unchanged
ledger: 32,014 native attempts, 353 model requests, 3,509,918 known tokens and
ten unknown-token requests within that subset.

The separate [historical source-bank supplement](../results/program-learning-costs-v1-20261113/historical-source-costs-001.md)
authenticates 30 original code-policy episodes across three source banks:
113 HTTP attempts, 1,351,230 recorded tokens and 2,125 environment steps.
Each source cell is counted once despite downstream reuse. Adding these
tokens gives 6,017,303 known tokens across the two stated scopes, with the
ten unknown-usage research requests still unresolved. This is not a
whole-project total or a per-method incremental cost.

## Completed comparisons

| Study | Original | Joint | Relevant stronger or equal control | Evidence |
|---|---:|---:|---|---|
| Active diagnosis / repair operators | 138/160 | 138/160 | B and text/code retrieval: 142/160 | [Combined comparison](../results/diagnosis-operator-factorial-v1-20261112/final-analysis.md); [retrieval controls](../results/repair-transfer-controls-v2-20261112/final-analysis.md) |
| Adaptive execution / monitor search | 160/220 | 180/220 | Random search: 210/220; direct replanning: 193/220 | [Full analysis](../results/adaptive-monitor-factorial-v1-20261112/final-analysis.md); [audit](../results/adaptive-monitor-factorial-v1-20261112/final-audit.json) |
| Skill structure / version routing V3 | 163/220 | 163/220 | A and fixed seed: 165/220 | [Full analysis](../results/skill-group-factorial-v3-20261113/calibration-closure-analysis-001.md); [supplemental audit](../results/skill-group-factorial-v3-20261113/calibration-closure-audit-001.json) |
| Skill structure / version routing V4 | 163/220 | 163/220 | A and fixed seed: 165/220; A uses 60 fewer queries than fixed seed | [Full analysis](../results/skill-group-factorial-v4-20261113/calibration-closure-analysis-001.md); [supplemental audit](../results/skill-group-factorial-v4-20261113/calibration-closure-audit-001.json) |
| Skill structure / version routing V5 | 163/220 | 163/220 | A and fixed seed: 165/220; A uses 60 fewer queries than fixed seed | [Full analysis](../results/skill-group-factorial-v5-20261113/calibration-closure-analysis-001.md); [supplemental audit](../results/skill-group-factorial-v5-20261113/calibration-closure-audit-001.json) |
| Sequential skill learning V2 | 140/160 | 140/160 at every checkpoint | Fixed structure and single version: also 140/160 throughout | [All 27 checkpoints](../results/skill-group-continual-v2-20261113/final-analysis.md); [audit](../results/skill-group-continual-v2-20261113/final-audit.json) |
| Sequential skill learning V3 | 140/160 | 140/160 at every checkpoint | Fixed structure and single version: also 140/160 throughout | [All 27 checkpoints](../results/skill-group-continual-v3-20261113/calibration-closure-analysis-001.md); [audit](../results/skill-group-continual-v3-20261113/calibration-closure-audit-001.json) |
| Sequential skill learning V4 | 140/160 | 140/160 at every checkpoint | Fixed structure and single version: also 140/160 throughout | [All 27 checkpoints](../results/skill-group-continual-v4-20261113/calibration-closure-analysis-002.md); [audit](../results/skill-group-continual-v4-20261113/calibration-closure-audit-001.json) |

The 220-case evaluations contain 100 clean scenes across ten tasks and two
60-case disturbance sets across six manipulation tasks. The continual V2–V4
checkpoints contain 100 clean and 60 strong-disturbance cases. Repeated scene
seeds and checkpoints are paired observations, not independent replicates.

The monitor joint arm has exactly the same physical trajectories as A, B,
stack, fixed threshold and periodic monitoring on all 220 paired cases. Joint
uses 1,662 state queries; B uses 1,127. Random search uses 1,778 queries and
completes 30 more cases. These are evaluation costs; the accompanying JSON
separately includes development, calibration and historical costs. Runtime
zero-token arms still have paid program-construction costs. No equal total
learning expenditure or statistically established dominance is claimed.

The [monitor mechanism report](../results/adaptive-monitor-factorial-v1-20261112/mechanism-report-001.md)
locates two observed failures: all learned joint thresholds are rejected by
calibration after generated API violations, and the deployed joint repair
invocations add no physical steps. It cross-checks all 220 paired cases against
the complete analysis and does not infer a unique causal explanation.

Skill V3 joint uses no learned skill body in its evaluation episodes and
matches the original trajectories on all 220 cases. A executes skill bodies in
150 episodes and gains two clean successes, with 2,160 queries versus the
original's 1,080. This does not establish a useful conditional-routing benefit.
Continual V2 shows neither old-task regressions nor future-task repairs in
the reported checkpoint comparisons; unchanged completion alone does not
demonstrate capability accumulation.

The [V2 rejection reconstruction](../results/skill-group-continual-v2-20261113/rejection-explanation-001.md)
checks all 27 audited checkpoints: every stage keeps the incumbent with an
empty candidate plan. Ten proposals pass validation, sixteen are invalid and
one is a provider failure; none supplies an eligible improved development
candidate. Stable scores therefore reflect retention of the original plan.

Continual V3's [complete rejection reconstruction](../results/skill-group-continual-v3-20261113/rejection-explanation-001.md)
also finds no accepted update across 27 stages: 24 stages have no eligible
improved development candidate; three fixed/single-version candidates reach
calibration but match incumbent completion at higher resource cost. Joint
never advances an improved candidate to this calibration gate. Fourteen
proposals are valid, twelve are invalid and one is a provider failure.
All checkpoints retain the original plan at 140/160, with no measured old-task
regressions or future-task repairs. Costs are 5,840 native attempts and 27 model
requests, including 540,305 known tokens and one unknown-usage request.

Continual V4's [complete rejection reconstruction](../results/skill-group-continual-v4-20261113/rejection-explanation-001.md)
finds no accepted update across all 27 stages: 25 stages have no eligible
improved development candidate, and two single-version candidates fail
calibration with unchanged completion and higher resource cost (2.505 to
3.475 and 0.935 to 1.325). Twenty-two proposals are valid, one is invalid and
four are provider errors. All checkpoints retain the original plan at 140/160,
with no old-task regressions or future-task repairs. Costs are 6,822 native
attempts and 27 model requests, including 478,842 known tokens and four
unknown-usage requests. More valid proposals did not produce skill accumulation.

V4's complete reconstruction covers 3,264 native attempts and eight model
requests (257,373 recorded tokens; no unknown usage). A deploys a learned
role-based grouping and executes skill bodies in 150 evaluation episodes,
using 2,100 queries versus the fixed seed's 2,160 at the same 165/220
completion. Joint, B, stack, atomic and fixed-boundary arms all deploy the
original fallback, with 163/220 completion and no learned-body execution.
Thus the small observed query reduction in A does not establish a joint
routing benefit. All 60 saved queries occur in BiPegTransfer: 20 in each
of the clean, strong and novel-disturbance groups, each containing ten scenes.
This is a trained task with a new source program. On learner-new task families,
A and the fixed seed have the same 79/90 completion, 2,193 steps and 900
queries. Their success and step totals also match in every task/condition
cell, so the observed query saving is not additional task completion.
The 252 calibration episodes are included in the complete
supplemental audit; the original inventory-failure report remains preserved.

V5's complete audit reconstructs 3,536 native attempts and eight valid model
proposals (253,599 tokens, no unknown usage and no invalid executions). The
revised reachability compiler and request contracts accept all eight V5
proposals, whereas two V4 proposals were invalid. The final joint arm still deploys the original fallback
and matches all 220 original trajectories. A again reaches 165/220 and saves
60 queries relative to the fixed seed, entirely within BiPegTransfer; there
is no extra completion or query saving on learner-new task families. These
revisions reuse the evaluation scene bank and are not independent confirmation
studies. Valid proposals alone do not establish useful skill accumulation.

## API documentation pilot

The separate [paired pilot](../results/monitor-api-contract-pilot-v1-20261113/summary.md)
reports control 6/12, abbreviated-API repair 7/12 and native-API-documentation
repair 11/12. The latter consumes 93,939 tokens versus 48,658 for abbreviated
documentation. One native-documentation proposal is rejected for undeclared
globals; its task nevertheless succeeds by continuing the original program.
The sole failed native-documentation task is a different BiPegTransfer case
that reaches the 50-step horizon. This is a small engineering experiment on
familiar task families, not a confirmed new joint algorithm or transfer result.

## Audit and publication scope

All four later skill studies—factorial V4/V5 and continual V3/V4—have passed
their complete supplemental audits. The first three preserve their original
calibration-inventory failures; continual V4 preserves its interrupted audit
attempt, which produced no completed original report. The
[amendment note](skill-factorial-calibration-audit-amendment.md) describes the
receipt-backed accounting and its tests. V4's subsequent
[analysis-dispatch correction](../results/skill-group-continual-v4-20261113/analysis-dispatch-amendment-001.md)
preserves a separate schema-mismatch error and the successful V4 analysis.

Completed reports, audits and terminal result records are published alongside
the raw evidence. Skill factorial V3's full run evidence is published in commit
`917f14d1a`, adding 94,224 files with 2,358,583,429 exact uncompressed bytes.
The monitor main study's complete evidence is published in `f76fbbb10`:
153,735 original study files, with 4,212 Windows-reserved paths carried in a
verified archive. See the [restoration and complete coverage record](../results/adaptive-monitor-factorial-v1-20261112/native-evidence-publication.md).
Continual V2's full raw evidence and checkpoint rejection reconstruction are
published in `64a921b40`, adding 154,403 original run files. All 154,406
files in that commit, including the three explanation artifacts, passed
exact-byte comparison before publication. The run inventory contains no
untracked evidence; only the operational `.suite.lock` remains ignored.
Factorial V4's complete raw evidence is published in `1ba5b93f2`, adding
97,633 files after exact-byte comparison. All 97,649 original study files
are indexed; only the operational `.suite.lock` remains ignored.
Factorial V5's complete raw evidence is published in `2c1206bea`, adding
105,058 files after exact-byte comparison. All 105,919 original study files
are indexed, with no untracked evidence and only `.suite.lock` ignored.
Continual V3's complete raw evidence is published in `2d3239666`, adding
131,359 files after exact-byte and credential checks. All 173,288 original
study files are indexed. The [publication verification](../results/skill-group-continual-v3-20261113/raw-publication-verification-001.json)
records that the committed Git tree equals the tree captured before and
after those checks, with the expected parent and complete file inventory.
Continual V4's complete raw evidence is committed in `eedf5d68a`, adding
190,967 files and retaining 203,283 original study files in total. Its
[publication verification](../results/skill-group-continual-v4-20261113/raw-publication-verification-001.json)
binds 22,698,064,344 newly added uncompressed bytes to the exact checked Git
tree, with no unresolved credential matches. Earlier learning-prefix
publications remain historical records; they are not used as substitutes
for these complete evaluation traces.
The API pilot has already been published with its raw evidence. Disjoint
campaign-cost aggregation and a source/evidence
comparison with the original three proposals are linked above. All main-study
semantic audits and their final cost reconciliation are complete. The evidence
does not establish a joint-algorithm advantage in any of the three studies.
The archived ICLR-format paper is unchanged by these research updates.
