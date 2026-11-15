# V1 regrasp comparator rejected by the native motion limit

All twelve attempts are settled and retained, but **six fault-case executions
contain rejected repair calls and cannot establish physical recovery efficacy**.
The hand-written body's 12 mm per-step speed exceeds the documented native
10 mm limit. `move_to` raises `ToolError` before taking an action. The six clean
executions succeed without activating the faulty branch.

The recorded-response transport can continue after a Python cell error, so its
`completed` status and valid receipt do not prove every program call executed
successfully. The original [native audit](native-audit.json) establishes the
complete jobs, actions, cost ledger, bindings and fault schedule. The separate
[strict runtime audit](runtime-audit.json) additionally inspects every primitive
exception and rejected tool response, identifies all six affected fault cases,
and disqualifies algorithm-effect claims from this batch.

The original final-summary writer also encountered a relative/absolute path
error after writing the complete native audit. A [separate closeout](final-audit.json)
binds that existing evidence and the runtime audit. No episode or native audit
was repeated, no original record was edited, and the writer failure is retained
as an implementation issue.

Charged cost: **12 native attempts, 434 physical steps, 196 public queries,
zero model calls**. Lower failed-run costs are not efficiency improvements.
The exact v1 body and all errors remain in [raw evidence](../../runs/recovery-grasp-repair-pilot-v1-20261116).

The prospective [v2 revision](../../docs/recovery-grasp-repair-pilot-v2.md) changes
only the speed expression to the legal cap and repeats the full six-case cohort
under both binding policies as twelve additional attempts. Its admission requires
both native comparison checks and the strict program-runtime audit. Regression
tests reproduce v1's rejection and verify the corrected full sequence against
a cap-enforcing stub; real native efficacy remains to be measured.
