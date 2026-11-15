# Compact-log revision of the six-arm diagnostic

Retain the complete experimental design, selection threshold, cases, six
treatments, native horizon, invocation cap and comparisons from
[v1](recovery-joint-state-diagnostic-v1.md). This revision changes event encoding
only. It is a separately frozen experiment, not a restart of the old ledger.

V1 completed 24 valid native references and passed all twelve physical/query
parity comparisons. Its runner then stopped before publishing a probe plan:
the native Python tool trims stdout to a head/tail preview when it exceeds
8,000 characters. Duplicating full old/fresh binding maps in both
`JOINT_STATE_SITE` and `MEMORY_PATCH_EVENT` exceeded that limit in four bimanual
reference cells. The resulting omitted JSON is not recoverable event evidence.
The separate interruption audit retains every attempt, all raw files and costs.
No factorial treatment ran in v1, and none of its missing events is inferred.

V2 keeps the pre-commit event to statement/checkpoint, public step and prior
recovery count. The immediately following existing `MEMORY_PATCH_EVENT` already
contains the independently captured old and shadow-fresh maps, plus actual
post-commit values. The reader joins these two records by source statement,
requires their order and same-cell pairing, and rejects duplicate, unpaired or
omitted output. It reconstructs the same selection/audit context without
printing those maps twice. No control statement, numeric precision, query,
motion, source variable assignment or native tool output limit changes.

All frozen v1 files remain unchanged. New compact compiler and entry-point
files are separately hashed. Scoped adapters reuse the v1 runner and auditor
with the compact compiler/reader; the actual revision identity is recorded in
every new job. The new audit identifies both its entry point and base auditor.

New budget remains at most 96 attempts, zero model calls and no within-study
retries. The 24 v1 attempts are additional: report both new costs and the
combined total of up to 120. New reference executions validate the changed
logging path before intervention allocation. All unavailable-site and
post-move-unavailable-body rules remain unchanged. Native parity and event
completeness are required again; a successful unit test alone does not reopen
the mechanism gate. No learning, transfer or full benchmark is admitted here.
