# Optimization-campaign cost accounting

`scripts/campaign_cost_ledger.py` inventories actual physical attempts and provider
records in all run directories ending `20261112`. It separately includes the
30 native episodes that constructed the three ten-task program cohorts. These
source costs are charged once, rather than once per replay, policy or scene.
Other first-phase benchmark episodes are outside this campaign's accounting
boundary; their published costs remain in the first-phase reports.

Every physical rerun counts, including parity checks, diagnostics and failed
attempts. Identical trajectories do not make two separately executed episodes
free. Each runtime API record is reconciled with its parent episode accounting
and raw request/response hashes. Newly generated helper records can appear both
inside episode accounting and as individual generation files; they are charged
once by their physical record path. Generation failures remain in the ledger.

Input and output tokens sum to the reported total. Cached input and reasoning
output are reported as subsets; they are never added again. Missing usage is
unknown, not zero. The campaign contains HTTP failures with unreported usage,
so known token consumption is a lower bound on the full consumed amount. No
currency figure is inferred without an actual applicable billing record.

The 219 allocation-policy replays reuse the recorded candidate evaluation matrix.
They do not represent 219 additional simulated robot trials. Their hypothetical
query budgets are reported by the allocation experiment, while actual generation
and physical evaluation costs appear once in this inventory.

Snapshots include all discovered run roots, manifest hashes, individual result
hashes, provider record hashes and known pending cases. A snapshot taken while
jobs run is explicitly incomplete. Summed process wall time describes occupancy
across concurrent processes, not elapsed experiment time or measured speedup.
Semantic success and trace validity remain the responsibility of each run's
independent artifact audit. Final accounting must refresh this inventory after
the remaining development and confirmation experiments finish.

## Completed inference, ongoing physical confirmation

The [third confirmation inventory](../results/efficiency-recovery-20261112/cost-inventory-confirmation-checkpoint03.json)
was captured after the online continuation exited successfully. All 244 online
matrix slots have terminal records: 136 native-reference episodes and 36 each
for local-first, periodic, and flag-triggered scheduling. The two classified
service-fault attempts remain among those records. The other confirmation slots
have a frozen zero-call configuration and continue to execute without inference.

| Cost category | Known input + output tokens |
|---|---:|
| Thirty source-program construction episodes | 1,351,230 |
| Candidate and helper generation | 1,024,005 |
| Runtime inference across development and confirmation | 10,735,229 |
| Total within the optimization-campaign boundary | **13,110,464** |

The confirmation online subset accounts for 706 requests and 9,032,662 known
tokens **within** the runtime row, not in addition to it. The complete campaign
inventory retains three unknown-usage requests: one earlier generation failure
and the two confirmation HTTP failures. Known usage from successful requests
inside interrupted episodes remains included. No applicable currency bill is
available, so these are resource totals rather than a monetary estimate.

This snapshot contains 2,772 physical attempts, including 1,013 confirmation
attempts, and 571 pending confirmation slots. It is not the final physical ledger
or a success-rate audit. The pending list and physical inventory are observed
separately while execution continues; the final ledger must be regenerated once
the complete matrix is terminal.
