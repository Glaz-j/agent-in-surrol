# Selective binding repair works online on all twelve exposed scenes

All **48 native executions** pass the complete audit;
`online_validation_passed=true`. The controller selects its update during
execution using current observations and existing source values. It does not
read a reference trajectory, future trace cursor, fault time, task/seed label or
final outcome. Every scheduled scene is included, including no-trigger cases.

| Online controller | Clean / 6 | Shifted / 6 | Total / 12 | Physical steps | State queries |
|---|---:|---:|---:|---:|---:|
| No binding commit | 6 | 2 | 8 | 482 | 215 |
| Direct-position roots at first eligible site | **6** | **6** | **12** | **469** | 214 |
| All roots at first eligible site | 3 | 5 | 8 | 518 | **211** |
| All roots at every open-jaw motion | 6 | 5 | 11 | 477 | 214 |

Selective updating gains four successes over no commit, four over full commit,
and one over the online open-jaw comparator, without a regression in this cohort.
The extra success over open-jaw refresh is displaced BiPegTransfer seed 1802.
Relative to that comparator, selective updating uses eight fewer physical steps
(1.68%) and the same number of state queries. These are small, descriptive
development results; the paired clean/shift cases are not independent task draws.

Full refresh improves three shifted cases relative to no commit but loses three
clean cases. Its unchanged aggregate 8/12 therefore conceals opposing effects.
All-source recomputation is not interchangeable with preserving program intent.
The separate [six-arm diagnostic](../recovery-joint-state-diagnostic-v2-20261116/README.md)
provides the controlled binding-value contrasts; this study tests end-to-end
online controllers rather than isolating a single variable's causal effect.

## What was verified

- All twelve empty-commit executions exactly match the earlier plain
  shadow-read/simple-recovery controller in actions, semantic public queries,
  final states and task outcomes.
- All 24 none/partial/full predecision comparisons match source snapshots and
  physical prefixes. The two no-trigger clean NeedlePick cases match throughout.
- Every logged decision independently replays from current numeric snapshots,
  the structural mask, remaining horizon and its own update count. All actual
  writes match the selected fresh roots; unselected roots retain their values.
- The partial and full controllers each trigger ten times. The empty controller
  records those decisions but performs zero commits. Open-jaw refresh commits
  at 36 sites. No previously unavailable scene is removed from the denominator.
- All 48 disturbance dispositions are verified: six zero-delta controls and
  six real displacements per arm. There are no skipped injections in this run.
- Full source reconstruction, frozen-input hashes, native receipts, budget
  settlements and raw evidence pass. All attempts are valid; none is unsettled.

The original source actions and native horizon remain unchanged. The same
simple physical recovery stays enabled at all original single-arm endpoints,
with its existing two-invocation limit. Every arm pays for shadow observations
even when it commits nothing. This is not a claim that recovery is unnecessary
or that observation is free.

## Research decision

The reference-trajectory allocator is no longer needed for this fixed rule's
observed benefit. Online selective updating is now a strong executable baseline
for the proposed learned source-state repair. It is still a hand-written
syntactic rule, not an automatically discovered or transferable learned method.

All three programs, both scene seeds and the displacement family were already
exposed. Earlier scheduled open-jaw/simple recovery also achieved 12/12 in its
own diagnostic, using a known timing boundary. This result supports online
feasibility, not superiority over all controllers or a final 100-scene claim.

Next freeze a train/test split of newly generated source programs, expose
canonical binding definitions and downstream uses to the repair learner, and
compare learned repairs against this rule, full/open-jaw refresh, simple physical
recovery and equal-budget direct program revision. Require actual learned edits
to improve continuation, test their replacement with fixed edits, and count all
generation and probing costs. The [existing-source inventory](../recovery-binding-source-coverage-v1-20261116/README.md)
also identifies conditional and augmented-assignment support needed for broader
coverage. Renaming checks alone do not establish source transfer.

## Cost and evidence

New cost: **48 native attempts, 1,946 physical steps, 854 state queries, zero
model calls and zero invalid executions**. Earlier diagnostic, stopped-run,
source-generation and discovery costs are additional. No learned-method
extension, new-source evaluation or final benchmark was executed in this study.

[Complete audit](final-audit.json) ·
[Raw runs](../../runs/recovery-online-binding-v1-20261116) ·
[Frozen protocol](../../docs/recovery-online-binding-v1.md) ·
[Runner and auditor](../../scripts/run_recovery_online_binding.py) ·
[Compiler](../../repro/recovery_online_binding/compiler.py)
