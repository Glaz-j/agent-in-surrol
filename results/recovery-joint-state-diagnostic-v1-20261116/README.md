# V1 stopped after valid references because native stdout omitted event data

The complete interruption audit validates **24 native reference executions**.
All twelve plain/logged pairs match in physical actions, semantic public-query
traces, initial/final states, success, physical steps and query counts. Each
reference group solves 8/12 cases. These are reference-controller outcomes,
not factorial treatment results.

The runner stopped during site selection, before writing `probe-plan.json` or
executing any of the six treatments. Four bimanual reference cells exceeded the
native Python tool's 8,000-character stdout limit. Its head/tail preview omitted
part of the duplicated `JOINT_STATE_SITE` JSON, causing `JSONDecodeError`.
Complete physical receipts do not supply the missing program-state events.

All raw data and the frozen v1 implementation are retained. There are no
unsettled claims, model calls or factorial executions. The audit reproduces
the omitted-output markers and malformed events and binds all evidence hashes.
This study remains **incomplete**; its mechanism comparison did not run.

Charged cost: **24 attempts, 964 physical steps, 430 public queries, zero model
calls**. A separately frozen [compact-log revision](../../docs/recovery-joint-state-diagnostic-v2.md)
retains the same design but prints each binding snapshot once and joins it to
its preceding compact metadata record. Its new attempts must be added to these
costs; the stopped attempt is not erased or restarted under the old ledger.

Evidence: [interruption audit](interruption-audit.json),
[raw executions](../../runs/recovery-joint-state-diagnostic-v1-20261116),
[original frozen protocol](../../docs/recovery-joint-state-diagnostic-v1.md),
[interruption auditor](../../scripts/report_recovery_joint_state_interruption.py).
