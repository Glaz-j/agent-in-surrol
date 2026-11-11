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
unknown, not zero. The campaign contains an HTTP failure with unreported usage,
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
