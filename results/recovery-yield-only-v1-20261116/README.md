# Complete early-yield ablation

The full fixed progress comparator completed at 38/48 versus direct regrasp's
35/48. This experiment removes only identical-target retry suppression and
keeps the paid holding probes and early yields. It preserves all 48 cases,
unchanged source programs, repair code and native budgets. Repeated targets
must execute native motion and pay for fresh observations.

Budget: 48 new native attempts, zero model calls, no retries. Five tests pass in
the pinned native environment, including exact decision replay, rejection of
the parent's suppressed-return evidence and installation in the actual native
host factory. Preparation validates the complete parent evidence and freezes
all dependencies. All 48 native attempts have now completed and passed the
[final audit](final-audit.json), including paid-decision replay and absence of
suppressed native retries.

| Controller | Success / 48 | Clean | Fault14 | Fault22 | Fault30 |
|---|---:|---:|---:|---:|---:|
| Direct regrasp | 35 | 12/12 | 9/12 | 8/12 | 6/12 |
| Early yield only | 35 | 12/12 | 9/12 | 8/12 | 6/12 |
| Early yield + repeat suppression | 38 | 12/12 | 10/12 | 8/12 | 8/12 |

Early yielding alone has exactly the same successes as direct regrasp. It loses
all three gains of the full wrapper: source-101 BiPegTransfer, seed 52000 fault14
and seeds 52000/52001 fault30. There are no gains over either comparator.
Thus, on this grid, identical-target suppression has a positive marginal effect
conditional on early yielding. The two fault30 gains still involve different
execution phases at a fixed disturbance time; stage-matched robustness remains
unestablished. All effects are concentrated in one source program.

New costs: **2,036 steps, 635 queries, zero model calls**, no unknown costs or
retries. On the 35 jointly successful episodes, early-yield-only costs 1,388
steps / 410 queries; direct regrasp costs 1,400 / 406 and full progress costs
1,384 / 408. This ablation does not pass the 10% efficiency gate. The full
wrapper remains the stronger comparator in both completion and these paired
costs. All 48 cases and failures remain in the denominator.

Compare with both direct regrasp and full progress control, keeping every gain,
regression, fault condition and joint-success cost. This is a mechanism ablation
on exposed development scenes, not a new learned method or final benchmark.

The next interface study supplies read-only remaining-operation metadata to a
recovery function, with a matched unknown-context variant. It first requires
native parity using the unchanged fixed body; any subsequent context-conditioned
generation must still beat the full 38/48 comparator and demonstrate transfer.

[Protocol](../../docs/recovery-yield-only-v1.md) /
[Manifest](../../runs/recovery-yield-only-v1-20261116/manifest.json) /
[Complete parent results](../recovery-motion-progress-control-v1-20261116/README.md)
