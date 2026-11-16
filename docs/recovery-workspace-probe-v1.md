# Observational workspace-clipping replay, v1

Freeze two native attempts before execution: the clean and fault snapshot
variants of source-100 BiPegTransfer in the complete 64-attempt controller
study, both using its exact compiled xy_regrasp program. Selection follows
inspection of the existing failure; this is an exposed-case diagnostic, not
held-out efficacy evaluation. No new seeds, model calls, program changes,
fault changes, retries or simulator transitions are allowed.

The host wraps the native two-arm `_set_action` and `psm.move` calls. It records
each arm's EEF pose and public tip position before the action, workspace bounds,
the unclipped translational command, the clipped command and the actual world
pose supplied to native move. Arguments and results are passed through.
The calculation is checked against the captured native command. These private
diagnostics never enter the robot program, public API or synthesis feedback.
EEF command bounds must not be interpreted as tip reachability bounds.

Before interpreting clipping, require exact parity with the historical case:
initial states, full requested/applied action trace, full public trace excluding
wall time, final state, success, steps and queries. Every native step must have
exactly one observer record containing both arm commands. Report clipping for
all actions and join recovery calls to their actual step intervals. Retain
both attempts and costs even if observation or parity fails; no replacement.

Limits: two rollouts, zero model calls, original native horizon, 240-second
worker watchdog. Freeze source audit/raw references, exact compiled program,
observer, worker, runner and this protocol in a published manifest before run.
Use the existing native worker, execution audit and budget ledger unchanged.

A clipped command is a witnessed actuator constraint, not proof that all
alternative motions or the other arm cannot reach the target. Any corrective
algorithm requires a separate prospective experiment. This replay admits no
learned method to transfer or the final benchmark.
