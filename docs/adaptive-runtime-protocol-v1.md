# Public-progress arbitration: first implementation and gates

This is the first runtime prototype for research directions 2, 3 and 5 of the
[ten-mechanism plan](efficiency-recovery-protocol-v1.md), not the final algorithm.
All original adapters, scoring predicates and 50-step task horizons stay fixed.
All scenes in this stage are already exposed development scenes.

## Code boundaries

`long` retains the complete original assistant messages and cell boundaries.
`short` splits Python only between top-level AST statements. Compound statements,
loops and functions stay atomic. `adaptive` groups setup/empty-hand transit, with
boundaries after gripper/bimanual/closed-grip motion or two motion calls. No
in-flight primitive or Python computation is interrupted or resumed.

The segmentation experiment changes host checkpoint frequency; local dispatches
are not LLM calls. It does not imply that Python statement splitting improves
robotics. Exact low-level requested/applied actions and per-step tip positions
must first match P0 for all three source tasks in all three modes. This gate
passed **9/9**, recorded in `results/efficiency-recovery-20261112/adaptive-parity-audit.json`.

## Monitoring and local continuation

Both monitors honor terminal success and never treat an immediate unattached
closed grip as failure: the documented attachment appears after lifting. The
flag reference alarms on unfinished movement or a completed closed lift without
attachment. The progress reference additionally permits an open-gripper approach
that has reduced its target distance by at least 25% and remains at least 3 mm
above the live grasp point. An unattached lift with at least 2 mm observed object
rise is allowed to continue. These are explicit hand-designed heuristics, not
learned failure probabilities or a novel theoretical guarantee.

Local continuation repeats the last unfinished single-arm target using its same
gripper, orientation, speed and tolerance. It estimates needed steps from residual
distance/current speed, permits at most five additional steps, reserves two
remaining steps, and allows at most two interventions per episode. It does not
implement a regrasp, change a target, or constitute a learned recovery library.
The same continuation helper is used by both local-retry monitor baselines.

Runtime modes:

* `fixed`: cached program only, no extra monitoring state queries.
* `retry_flags` / `retry_progress`: corresponding monitor plus the shared local
  continuation; no model requests.
* `hybrid_flags`: model takeover on a flag alarm, without local continuation.
* `hybrid_progress`: try bounded continuation first on a progress alarm, otherwise
  request model takeover while online budget remains.
* `periodic`: a fixed two-motion **takeover milestone**, followed by online
  control. This is not yet a repeated fixed-frequency inference scheduler.
* `online`: native model-driven control from the initial state.

After model takeover, the old cached tail is abandoned. A later model response
can reuse the persistent namespace but receives current public states and the
monitor assessment. It has the same native API, expert task knowledge, action
horizon and success predicate. All extra state observations use `robo.state()`
and are counted in the primitive ledger. The ordinary native task card remains
shared (including its existing initial scene fields); no new scenario label or
expert waypoint is supplied. Provider inputs/outputs are archived separately
because they include the extra progress message beyond native transcript files.

Model budgets are 0/1/2/4, with `gpt-6-astra`, high reasoning and 8192 output-token
limit. Every HTTP attempt counts. A provider error stops the native retry loop,
including its special 429 handling; no unknown usage is converted to zero.
Episodes with online access get 600 s plus a 30 s outer watchdog; offline episodes
get 120+30 s. Full-loop wall time and provider wait are separate metrics.

## First gates and development matrices

1. Pure tests cover segmentation semantics, success-before-alarm, delayed grasp
   attachment, budgeted continuation and provider-failure termination.
2. Nine real fixed-program episodes establish exact action/trajectory parity.
3. Four PegTransfer seed-1 clean episodes test both local monitors in short and
   adaptive blocks, including a known failed P0 case. They are plumbing/gate
   cases and remain exposed development data.
4. A 72-episode offline screen crosses three tasks, seeds 1/2, clean/attenuation,
   `fixed`/`retry_flags`/`retry_progress`, and short/adaptive blocks.
5. After the live smoke passes, an initial online pilot crosses three tasks,
   seed 1, attenuation, adaptive blocks, four modes (`online`, `hybrid_flags`,
   `hybrid_progress`, `periodic`) and a two-call maximum: 12 episodes. This is a
   bounded pipeline and cost check, not an adequately powered final comparison.

The remaining work still includes repeated-frequency scheduling, learned/reused
recovery alternatives, stronger calibrated stress conditions, matched budget
curves, factorial combination, independent confirmation and all-task assessment.
Do not interpret completion of these gates as completion of the full objective.

## Completed three-way block comparison

The matched long-block extension adds 36 episodes to the previous 72, covering
all nine method/block combinations on the same twelve scenes. Its twelve fixed
programs match P0 low-level actions exactly. The cross-suite report verifies the
same implementation and initial scene/observation/scenario hashes for every pair.

| Monitor | Long successes | Short successes | Adaptive successes |
|---|---:|---:|---:|
| None | 10/12 | 10/12 | 10/12 |
| Flag retry | 10/12 | 11/12 | 11/12 |
| Progress retry | 10/12 | 12/12 | 12/12 |

For the progress monitor, short blocks use 446 total public state queries and
254 dispatches; adaptive blocks use 238 queries and 114 dispatches. They execute
six versus two local continuations. On the ten scenes successful in all nine
groups, short progress uses 369 environment steps and adaptive progress 365.
These are measured operations, not an API-cost or end-to-end speedup claim: no
model is called in this comparison and public queries are inexpensive here.

Both block sizes remain development choices. In the stronger BiPegTransfer
failure trace, an unfinished descent is followed immediately by gripper closure
and a lift without an object. Adaptive blocks may hide this intermediate
boundary. A ten-episode diagnostic on both exposed strong-attenuation BiPeg
scenes evaluates all five non-expert policies with short blocks before adding
more complex recovery logic. Those deliberately selected failure cases cannot
establish general success or independent confirmation.
