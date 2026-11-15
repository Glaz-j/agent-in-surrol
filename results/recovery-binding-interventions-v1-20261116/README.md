# Controlled binding-continuation dataset: frozen plan, execution in progress

The preceding [62-attempt fixed-control study](../recovery-fresh-source-screen-v1-20261116/README.md)
found fixed xy refresh strongest on the supported development cases, while
broader refresh introduced normal-scene regressions. This study isolates the
effect of individual writes before another policy-generation round.

The frozen eligibility pass retains all **12 source/condition cases**. Nine have
matched pre-intervention states and an unambiguous motion clock. Source 101
NeedlePick clean has no numerical write difference; the two source 101
BiPegTransfer conditions remain unsupported. No case is selected by success or
final cost. All exclusions are recorded in [eligibility](../../runs/recovery-binding-interventions-v1-20261116/eligibility.json).

There are **24 binding allocations and 68 scheduled native attempts**, with zero
model calls. Vectors receive keep/xy/z/full refresh; scalars and observation
objects receive keep/full refresh. Coordinate operations on non-vectors are
explicitly not applicable. All other writes remain disabled, while sensing,
physical recovery, source actions and task horizons retain the no-update scaffold.

The complete audit must check exact physical and public-call prefixes, matched
canonical inputs, all selected writes and whole-trajectory parity for keep.
The final dataset and learning-headroom analysis are not available yet. This
plan is not a claim that any intervention works or that a learned method improves
on xy refresh.

The subsequent analysis will compare both marginal operations and complete
episodes against the actual fixed-xy controller. Faster failure is not a saving;
local action headroom is not a complete-controller improvement. Repeated binding
allocations are not independent task trials, and individual effects cannot be
added to predict joint policies.

[Frozen manifest](../../runs/recovery-binding-interventions-v1-20261116/manifest.json) ·
[Intervention protocol](../../docs/recovery-binding-interventions-v1.md) ·
[Learning gate](../../docs/recovery-binding-learning-gate-v1.md)
