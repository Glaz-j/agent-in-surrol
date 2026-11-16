# Completed fixed-controller screen on four native-equivalent source pairs

All **64 native attempts passed the complete audit**, with no unsupported slots,
invalid executions, missing costs, or retries. The stronger fixed regrasp rescues
six of eight disturbed executions. **No completion or cost crossing supports
choosing different controllers for the two source variants in this library.**

| Controller | Clean successes | Fault successes | Steps, all 16 | Queries, all 16 |
|---|---:|---:|---:|---:|
| Original program | 8/8 | 0/8 | 596 | 92 |
| Fixed xy update + endpoint continuation | 8/8 | 0/8 | 606 | 260 |
| Full direct-position update + endpoint continuation | 8/8 | 0/8 | 626 | 262 |
| Fixed xy update + 0.5 mm contact-tolerance regrasp | 8/8 | 6/8 | 650 | 284 |

These eight cases per condition are **four source/scene pairs, each executed in
two code variants**, not eight independent scenes. Regrasp succeeds on both
variants of source-100 PegTransfer, source-101 NeedlePick and source-101
PegTransfer. Both source-100 BiPegTransfer variants still fail. The original
inventory remains six source programs; two lack the required height expression.

New execution cost: **64 attempts, 2,478 physical steps, 898 public queries,
zero model calls**. Aggregate costs include failures and are accounting, not
speed comparisons. On the eight common clean successes, regrasp and original
both use 280 physical steps, while regrasp uses 128 queries versus 46. The
regrasp controller changes both applicability and body relative to endpoint
continuation, so this comparison does not isolate either component alone.

Evidence: [complete audit and every execution](final-audit.json),
[remaining source uses](remaining-context.json),
[controller-choice headroom](controller-choice-headroom.json),
[observable prefixes and physical recovery witnesses](observable-boundaries.json).

## What the code contrast does and does not establish

All 32 snapshot/inline outcome comparisons retain the same success result.
Original, xy endpoint and xy regrasp retain identical complete actions and
public traces across both variants. Full position refresh changes trajectories
in the two PegTransfer pairs: on clean inline code it adds ten steps and one
query per source (34 to 44 steps and 38 to 48 steps). Fixed xy avoids that cost
for both code variants; there is no opposite cost preference requiring a
continuation-dependent choice.

Across all eight source/condition groups, a hindsight selector choosing among
the four controllers separately for each variant gains **zero completions**
over the best single controller for that pair. There are no strict completion
crossings or success-only Pareto cost crossings. This is a finite-library
development result, not a proof about every possible recovery program.

Of 16 actual recovery invocations across all controllers, only four still have
an edited height read ahead: the regrasp calls for the two PegTransfer sources,
each in two variants. Those calls still produce identical trajectories and
successful outcomes across the variants. NeedlePick and BiPegTransfer have
already consumed their edited height read at their actual recovery times.

The observable-prefix analysis retains 80 comparisons: 38 have identical
complete public traces; 42 have a first differing public call at an exactly
matched observable boundary and physical-action prefix. **Twenty-four of those
42 differences are at step zero**, where instrumentation adds observations.
These are not 42 local recovery effects. The report preserves all comparison
members and explicitly makes no matched-intervention claim.

## Physical recovery and the next decision

All six successful disturbed regrasp executions show an attachment gain at a
recorded primitive boundary during recovery, followed by full-task completion.
BiPegTransfer instead uses two positive-step recoveries, from step 23 to 30 and
35 to 41, without an attachment gain at the recorded call boundaries. There
are 20 and nine native steps left after those calls respectively. The first
failure therefore cannot be explained solely by having exhausted the remaining
task budget. These endpoint observations do not certify every internal contact
transition inside a primitive.

Do not fit a continuation-conditioned selector to this matrix or expand it to
the final benchmark: the hypothesized choice advantage was not demonstrated.
Retain the fixed regrasp as a stronger comparator, investigate the physical
grasp failure and the information available to body synthesis, and finish the
separate independent-search stability study. No learned method is admitted by
this result. Normal 10-task coverage, fresh held-out testing and independent
environment validation remain outstanding for a future admitted algorithm.

## Frozen design before execution

All **32 controller applications compile**, covering **64 native slots**:
four source pairs, snapshot/inline variants, clean/fault conditions, and four
controllers. No outcome is available at this freeze. The
[manifest](../../runs/recovery-suffix-pair-controls-v2-20261116/manifest.json)
reserves 64 rollouts, zero model calls and no retries.

Controllers are original code, fixed xy plus endpoint continuation, full
direct-position refresh plus the same endpoint continuation, and fixed xy plus
the published 0.5 mm contact-tolerance regrasp. All task goals, native horizons,
action parameters and the step 22–24 gripper fault are fixed. The controller
code is unchanged from the existing simple comparators.

The [initial preflight](../recovery-suffix-pair-controls-v1-20261116/README.md)
rejected twelve inline applications because its compiler accepts only original
source artifacts. It is closed with zero native attempts and zero model calls.
The [v2 protocol](../../docs/recovery-suffix-pair-controls-v2.md) admits only the
four exact parity-audited descendants, retaining ancestry and all native checks.
Three adapter tests pass; the frozen original compiler remains untouched.

Both variants of each source are paired observations, not independent tasks.
The underlying inventory remains six sources, with four supporting this source
construction. Normal and disturbed completion have separate denominators of
eight per controller. All failures, unsupported slots, runtime errors and
costs must remain visible in the final report.

## Whether the code difference is still ahead of a recovery

The original normal traces already show an important scope restriction:

| Source | Starts of motions reading the rewritten height |
|---|---|
| 100 PegTransfer | 21, 30 |
| 100 BiPegTransfer | 14 |
| 101 NeedlePick | 20 |
| 101 PegTransfer | 21, 30 |

These timings come from the [completed parity traces](../recovery-suffix-pair-parity-v1-20261116/final-audit.json),
not from the new fault outcomes. In the original sequence, the single edited
height read in BiPegTransfer/NeedlePick has already occurred by fault step 22.
Only the two PegTransfer programs have a later allocated read. Instrumented
controllers can change timing, so the final analysis uses their actual source
monitor indices instead of assuming these normal timings hold.

The [remaining-context analyzer](../../scripts/analyze_suffix_control_context.py)
maps each actual repair to source moves and checks which edited uses remain.
Two tests cover the four real sources and invalid-index rejection. A remaining
use is not proof that different repairs are optimal; an already-consumed use
cannot support that particular continuation claim.

Whole-controller comparisons are a headroom screen. Any claimed local effect
will still need a separately allocated, matched-boundary experiment. No learned
method is admitted to transfer or the final benchmark by this compilation.
