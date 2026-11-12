# Sequential task batches and retained native skill versions

The [frozen protocol](../runs/skill-group-continual-v1-20261113/manifest.json)
implements the remaining sequential-task portion of scheme three. It starts
fresh libraries rather than borrowing learned factorial candidates or outcomes.
The separate eight-arm factorial still supplies A/B/stack/joint comparisons.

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
group interventions per scene/version cover early and late eligible groups. All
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
[runner](../scripts/run_skill_group_continual.py) and
[execution snapshot auditor](../scripts/audit_skill_group_continual_snapshot.py)
are available. Final sequential-learning reconstruction, paired analysis and
publication of complete evidence are still required. No continual-learning benefit
has yet been established.
