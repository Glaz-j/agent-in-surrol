# Verified mid-execution displacement exposes additional failures

All 18 scheduled native executions passed the complete audit. The six
zero-displacement controls match the original execution exactly in physical
actions, final state, success, step count and semantic public-query traces.
All six nonzero displacements were applied and verified, after a prior public
state observation, with identical pre-injection physical prefixes.

| Condition | Success / 6 | Physical steps | Public state queries |
|---|---:|---:|---:|
| Original, clean | 4 | 231 | 40 |
| New recorder, zero displacement | 4 | 231 | 40 |
| Target displaced +4 mm in x before native step 6 | 1 | 248 | 40 |

These are three fixed, previously exposed source programs and two exposed
development seeds per program. They are not the separate ten-task normal
benchmark, online model regeneration, a held-out transfer test or a recovery
algorithm comparison. Three originally successful cases become failures;
the two original failures remain failures. No seed or trigger was replaced.

The target translation preserves its orientation and velocities, the task
goal and the simulator step counter during injection. All conditions start
from the same complete scene and observation state. Host injection records
are bound into each native result's raw evidence hashes. No model call,
controller query, source-code edit or extra physical-step allowance is added.

Total new cost: 18 native attempts, 710 physical steps, 120 public state queries,
zero model calls and zero invalid attempts. All six scheduled shifted cases
were attempted and physically verified; none was skipped for an attached
target or an early episode end.

This establishes a usable physical disturbance adapter and a measured failure
contrast in this development set. It does not establish stale-variable
causality or a new recovery capability. The next algorithm comparison must
include simple continuation, generic observation/binding refresh, geometric
correction and generated-code controls with documented equal access and costs.

See the [complete audit](final-audit.json),
[frozen protocol](../../docs/recovery-disturbance-preflight-v1.md),
[runner and auditor](../../scripts/run_recovery_disturbance_preflight.py), and
[native evidence](../../runs/recovery-disturbance-preflight-v1-20261116).
