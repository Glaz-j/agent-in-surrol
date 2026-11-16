# Complete fixed-controller screen on four native-equivalent source pairs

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
