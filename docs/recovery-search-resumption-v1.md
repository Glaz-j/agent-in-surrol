# Continue an interrupted independent search without retrying trials

On 2026-11-16 the original search tool handle was unavailable and inspection of
the native Linux process namespace found no search runner or native worker.
The immutable ledger contains 2,851 physical claims and 73 model requests. Nine
of 66 scheduled proposal rounds have complete records. Two physical claims in
`r1/matched_random` lack outer process receipts. Both have complete inner native
results and raw evidence; their outer exit codes and wall times were not recorded.

The continuation must not infer successful process exit from an inner result.
Record an explicitly unobserved exit marker, unknown timeout/PID/outer duration,
and invalid native receipts for these two claims. Preserve their raw results,
actions and observations verbatim. Charge their recorded 37+37 physical steps
and 8+4 public queries, retain the original claims, and settle them as runtime
errors. Do not repeat either episode or count either as an audited success.
The final search report must retain and disclose these infrastructure failures.

Before any reconciliation, freeze a continuation manifest binding the source
manifest/implementation, the previous budgets, all existing job and result
anchors, search/model outputs, applications, matrices and learning records.
Check that no native owner is live and hold the existing exclusive suite lock.
Publish the continuation protocol, source and manifest before mutation.

Run the original frozen search function through narrowly scoped replay adapters:

- Existing budget creation validates the exact owner and limits.
- Writes to existing JSON require exact object equality and never overwrite.
- Existing planned request bytes must match exactly; mismatches stop execution.
- Existing model proposals validate request bytes, claim ownership, recorded
  costs and submissions, and return their recorded result without a request.
- Existing native jobs validate the expected program, case, physical condition,
  policy, claim, receipt, costs and raw evidence, and return the original row.
- Absent attempts use the unchanged original execution/proposal functions and
  the original remaining budget. No new budget or automatic retry is granted.

The adapters do not change sampling, feedback construction, body generation,
acquisition, candidate ranking, final screening, model settings or native code.
All previously written derived artifacts must reconstruct exactly. New artifacts
reflect the two explicitly invalid interrupted records where applicable. An
unfinished model request, mismatched artifact or unaccounted claim stops this
continuation instead of issuing another request.

This is an execution-continuation amendment, not a new search repetition and
not a claim that all native attempts are valid. The ordinary complete search
audit remains required; a separate continuation record binds the newly supplied
process/receipt provenance. If another interruption occurs, inspect and freeze a
new continuation record; do not blindly rerun this one after reconciliation.
