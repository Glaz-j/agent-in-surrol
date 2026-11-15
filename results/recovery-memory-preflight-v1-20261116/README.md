# Explicit binding commits pass twelve native parity checks

All **12 native executions** are valid and the frozen compiler-semantic gate
passes. The six empty-commit episodes preserve the original instrumented
controller's physical actions, final states, success and step counts. The six
full-commit episodes preserve the existing all-refresh controller in those
quantities and in complete semantic public-query traces/counts.

Every declared patch site executed in all twelve episodes. All logged selected
bindings equal their shadow-fresh values after the commit; every unselected
binding retains its old value. All initial-state comparisons and physical
displacement checks pass. There are no invalid attempts, retries or model calls.

| Configuration | Successes / 6 | Physical steps | Public queries |
|---|---:|---:|---:|
| Empty commit, endpoint recovery disabled | 3 | 235 | 76 |
| Full commit, endpoint recovery disabled | 4 | 258 | 76 |

Each configuration includes three clean and three displaced scenes using the
three already exposed source programs and seed 1802. Full commit improves the
two displaced single-arm cases but regresses on the clean bimanual case; both
configurations fail the displaced bimanual case. These reproduce their
respective old controllers; they are not evidence for a new recovery algorithm.

Empty commits deliberately pay for the same shadow observations even though
they change no original bindings. Their six episodes incur **36 additional
queries** over the original controller (4, 4, 5, 5, 9, 9). Full commits require
no additional queries over the old all-refresh controller. Equal query counts
between the two new configurations do not imply equal observed values after
their physical trajectories diverge. The old control study's failed
pre-disturbance mechanism gate remains unchanged.

Total new cost: **12 attempts, 493 physical steps, 152 public queries, zero
model calls**. The prior 72-control study, its 18 physical preflight episodes,
and historical discovery costs are additional.

This establishes empty/full commit semantics. A synthetic unit test also checks
that a partial commit updates a grasp position while retaining an intentionally
anchored reference height, but **no useful partial mask has yet been demonstrated
in native execution**. There is no learned binding selector or transfer result.

A separate [joint intervention interface](../../docs/recovery-joint-state-interface-v1.md)
now composes a selected pre-move binding commit with a post-move physical body.
Its three tests pass, including twelve real-program factorial compilations,
preserved native transport/source statements, and explicit bimanual/single-arm
checkpoint mapping. Its native factorial experiment remains unexecuted.

Evidence: [full audit](final-audit.json),
[frozen protocol](../../docs/recovery-memory-preflight-v1.md),
[raw executions](../../runs/recovery-memory-preflight-v1-20261116),
[runner and auditor](../../scripts/run_recovery_memory_preflight.py).
