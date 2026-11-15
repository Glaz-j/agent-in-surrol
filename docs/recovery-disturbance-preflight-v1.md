# Mid-execution target displacement: physical preflight

This infrastructure experiment tests a missing condition in the earlier
recovery studies: the target moves after source-program observations. It does
not train, select or generate a recovery, and has no final-test access.

Use the same three exposed source programs (NeedlePick, PegTransfer and
BiPegTransfer) and the already exposed development seeds 1802 and 1803. Execute
all six cases under three conditions, giving exactly 18 scheduled native
attempts and zero model calls:

- Unmodified native execution with clean initial geometry and no attenuation.
- The new recorder with zero displacement immediately before native step 6.
- The new recorder translating the native target object by +0.004 metres in x
  at the same fixed step, with zero y/z displacement.

The trigger is a physical step index, not selected from outcomes or program
checkpoint labels. It fires at most once. If the target is attached to either
arm, record a skipped injection and do not retry later. Episodes ending before
the trigger also remain in the scheduled denominator. These cases do not pass
the intended injection check; do not substitute seeds or choose an easier time.

Move only the target object's base pose, preserving orientation and both
velocities. Keep the task goal, fixtures, robot states, success predicate and
native physical-step counter unchanged by the instantaneous injection. Resume
ordinary native physics immediately afterward. Do not recompute expert
waypoints or expose host injection parameters to the program. Public state
observations naturally reflect the moved object. No new public query is added
by the host recorder. Internal measurement work is included in episode wall
time; it is not a policy observation.

Run one preflight episode at a time using the original watchdog and budget
ledger. The new child uses the unchanged native episode with only its host
scenario specification and recorder replaced. Baseline episodes use the
unchanged worker directly. No retries, additional horizon, added source cells,
code edits or model requests are allowed. Freeze and publish source/protocol/
manifest before the first attempt.

Audit all claims, settlements, process receipts, native validity and raw hashes.
Require equal complete initial state across all three conditions. Require the
zero-displacement condition to match the original physical actions, final
state, success, step count and semantic public-query trace exactly, ignoring
only measured wall times. For shifted episodes require the original physical
prefix up to the trigger, at least one earlier public state observation,
measured requested displacement, unchanged goal/orientation/velocity and zero
extra simulator steps during injection. Injection records must be included in
the native result's raw evidence hashes.

Report scheduled, attempted and verified injections separately. The admission
condition is all 18 native executions valid, six exact zero-displacement parity
pairs and six verified nonzero injections with paired pre-injection prefixes.
Task failures are valid physical executions and remain reported. No requirement
that the displacement causes failure is used to admit or tune this adapter.

A successful preflight establishes only this limited disturbance interface.
It does not establish stale-variable causality, recovery necessity, difficulty,
algorithmic improvement or transfer. Slip and receiving-fixture disturbances
remain unimplemented. A later algorithm comparison must freeze its own scenes,
controllers, access rules and budgets, including generic refresh, geometry,
fixed-library and program-repair controls.
