# Selective binding updates recover four cases; an extra endpoint repair adds no benefit

All **84 native executions** pass the complete audit and
`mechanism_comparison_valid=true`. All twelve plain/logged references match.
All sixty treatment/reference pre-commit pairs share the same public trace,
complete host physical state, prior decisions and physical action prefix. All
thirty within-mask skip/force pairs match at their original move's endpoint.
Every selected binding commit and exact forced body is verified.

Ten of twelve scheduled scenes meet the frozen intervention rule. The two
unavailable scenes are clean NeedlePick cases `p0-s1802-clean` and
`p0-s1803-clean`; no eligible position discrepancy reaches the fixed 1 mm
threshold. Both succeed under the reference. They remain in the scheduled
cohort and were not rerun under each treatment. The table below describes the
**ten selected scenes**, not a ten-task benchmark or twelve-case deployment.

| Binding update at the selected source move | Selected endpoint treatment | Successes / 10 | Physical steps | Public queries |
|---|---|---:|---:|---:|
| None | Skip | 6 | 408 | 193 |
| Direct-position variables only | Skip | 10 | 395 | 192 |
| All dependency-slice roots | Skip | 7 | 433 | 194 |
| None | Force simple body | 6 | 408 | 203 |
| Direct-position variables only | Force simple body | 10 | 395 | 202 |
| All dependency-slice roots | Force simple body | 6 | 444 | 195 |

The partial mask gains four complete tasks over the empty commit with no lost
case: both displaced NeedlePick scenes, displaced PegTransfer seed 1802 and
displaced BiPegTransfer seed 1802. It also saves thirteen physical steps and one
public query across these ten trajectories. Compared with full refresh under
skip, it gains three bimanual cases without regression.

This partial mask is a fixed syntactic rule: refresh numeric positions copied
directly from public observations while retaining state objects and computed
reference values. It is not model-generated code, learned intent or a learned
applicability rule. Before and after the selected site, **the same existing
simple recovery remains enabled**. The result does not show that physical
recovery is unnecessary throughout the episode.

## What the paired traces establish

For both empty and partial masks, all ten extra forced bodies execute zero
physical steps. They consume recovery invocations and add ten total queries
without improving success. With full refresh, four forced bodies execute six
steps each; none adds a success, and one turns the clean PegTransfer seed-1802
success into failure. Full-episode costs differ from the sum of local recovery
steps because subsequent execution and remaining budgets also change.

The [binding contrast analysis](binding-contrasts.json) records twenty
none/partial/full contrasts, including the original source motion, exact
old/fresh/after values and the actual move arguments. Sixteen contrast rows
change the source move arguments between partial and full refresh. Examples:

- Clean BiPegTransfer seed 1802: full refresh changes the handoff target height
  from about 3.688 to 3.83636 in the simulator's scaled coordinates. Partial
  refresh retains the original `high` and `handoff1` references and succeeds.
- Clean PegTransfer seed 1802: full refresh raises the transport target from
  about 3.713 to 3.88786. Forcing another six-step endpoint completion then
  changes the full-refresh outcome from success to failure.
- Displaced BiPegTransfer seed 1802: partial refresh changes the grasp-derived
  horizontal coordinates while retaining the old height; full refresh also
  changes the height and state object. Only the partial treatment succeeds.

These are audited **groups of binding changes**. Several roots can differ, so
the contrasts do not isolate a single variable's causal contribution. The
source-state values are experimental evidence, not allowed identity features
for a future transferable policy.

## Scope and next decision

This study uses three already exposed programs, two already exposed scene
seeds and one previously defined displacement family. The site allocator uses
the recorded reference trajectory and a unique public-call cursor for exact
pairing. The rule does not use final success or the known fault time, but a
preselected per-case source index is still not an online deployment policy.
No learned method, held-out source transfer or final benchmark is admitted.

The earlier scheduled open-jaw-refresh/simple-recovery baseline already solves
all twelve exposed scenes in its own diagnostic. The present result establishes
selective-update effects, not superiority to every strong fixed controller.
The fixed partial rule must become a comparator for subsequent synthesis. A
next implementation needs online triggering without a future trace cursor,
canonical program context and unseen-source tests before it can support the
goal of automatically discovering transferable recovery programs. Generating
more endpoint bodies alone is not supported by these observations.

## Complete cost accounting

New cost: **84 attempts, 3,447 physical steps, 1,609 public queries, zero model
calls**, no invalid or unsettled attempts. This includes 24 reference executions
and 60 treatment executions. The stopped v1 adds 24 attempts, 964 steps and
430 queries: **108 attempts, 4,411 steps and 2,039 queries combined**. Earlier
interface validation, controls and code discovery are further additional costs.
The v1 omission record remains intact; no missing event was fabricated.

Evidence: [complete audit](final-audit.json),
[binding contrasts](binding-contrasts.json),
[raw executions](../../runs/recovery-joint-state-diagnostic-v2-20261116),
[frozen revision protocol](../../docs/recovery-joint-state-diagnostic-v2.md),
[stopped-v1 audit](../recovery-joint-state-diagnostic-v1-20261116/interruption-audit.json),
[trace analysis script](../../scripts/analyze_recovery_joint_state.py).
