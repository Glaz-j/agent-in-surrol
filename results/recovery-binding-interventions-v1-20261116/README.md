# Single-binding interventions explain regressions but do not beat fixed xy

The preceding [62-attempt fixed-control study](../recovery-fresh-source-screen-v1-20261116/README.md)
found fixed xy refresh strongest on the supported development cases, while
broader refresh introduced normal-scene regressions. This study isolates the
effect of individual writes before another policy-generation round.

The frozen eligibility pass retains all **12 source/condition cases**. Nine have
matched pre-intervention states and an unambiguous motion clock. Source 101
NeedlePick clean has no numerical write difference; the two source 101
BiPegTransfer conditions remain unsupported. No case is selected by success or
final cost. All exclusions are recorded in [eligibility](../../runs/recovery-binding-interventions-v1-20261116/eligibility.json).

All **24 binding allocations and 68 native attempts** completed and passed the
execution and paired-state audit, with zero invalid executions and zero
model calls. Vectors receive keep/xy/z/full refresh; scalars and observation
objects receive keep/full refresh. Coordinate operations on non-vectors are
explicitly not applicable. All other writes remain disabled, while sensing,
physical recovery, source actions and task horizons retain the no-update scaffold.

The [complete audit](final-audit.json) verified exact physical and public-call
prefixes, matched canonical inputs, selected writes and whole-trajectory parity
for every keep continuation. The [headroom analysis](learning-headroom.json)
retains all 24 valid allocations. These are nine underlying development cases,
not 24 independent task trials.

Two previously descriptive clean regressions now have controlled single-write
counterparts:

- Source 100 NeedlePick, site 11: updating the grasp reference's z component
  alone changes a successful keep continuation to failure. Full refresh also
  fails, whereas xy refresh preserves the complete keep trajectory. This
  supports the historical-height mechanism identified in the preceding study.
- Source 100 BiPegTransfer, site 18: updating the handoff reference's z component
  alone also changes success to failure. Full refresh fails; keep and xy succeed.
  Separately updating the other three eligible bindings does not cause failure
  in this continuation. This isolates a sufficient harmful write under the
  frozen remaining controller; it does not establish additive effects.

In all five eligible shifted cases, updating the direct-position vector with
xy or full refresh turns a failed keep continuation into a successful one.
The remaining individual writes do not supply an additional completion rescue.

**No tested continuation improves completion over the actual complete fixed-xy
controller, and none reaches the frozen cost-saving gate**: at least 10% fewer
total steps without more queries, or 10% fewer queries without more steps,
with both episodes successful. The marginal xy comparison also has no oracle
completion or qualifying remaining-step advantage. Faster failed episodes are
not savings. These are measured negative results within this intervention
space, not a general impossibility result for recovery.

Research decision: do not spend another model-generation round rediscovering
the fixed xy rule. Preserve these causal examples and examine failures that
require physical recovery as well as state repair. A separate
[gripper command-fault qualification](../../docs/recovery-gripper-fault-smoke-v1.md)
has been specified prospectively; it changes no historical experiment.
No learned method is admitted by this dataset.

New cost: **68 native attempts, 2,794 physical steps, 1,187 public queries,
zero model calls, zero unknown action/query costs**. Earlier source generation,
replay and fixed-controller studies remain additional costs. The analysis adds
no native or model calls.

[Frozen manifest](../../runs/recovery-binding-interventions-v1-20261116/manifest.json) ·
[Intervention protocol](../../docs/recovery-binding-interventions-v1.md) ·
[Learning gate](../../docs/recovery-binding-learning-gate-v1.md)
