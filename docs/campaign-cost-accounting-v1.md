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
independent artifact audit.

## Completed campaign inventory

The [final inventory](../results/efficiency-recovery-20261112/cost-inventory-confirmation-final.json)
was captured after both continuation processes exited successfully. It passes
the inventory checks, has no pending declared cases, and contains all 1,584
original confirmation attempts. The 244 online slots comprise 136 native-reference
episodes and 36 each for local-first, periodic, and flag-triggered scheduling.
The two classified service-fault attempts remain among those records. The other
1,340 confirmation slots use the frozen zero-call configuration.

| Cost category | HTTP attempts | Known input + output tokens | Requests with unknown usage |
|---|---:|---:|---:|
| Thirty source-program construction episodes | 113 | 1,351,230 | 0 |
| Candidate and helper generation | 62 | 1,024,005 | 1 |
| Runtime inference across development and confirmation | 830 | 10,735,229 | 2 |
| Total within the optimization-campaign boundary | **1,005** | **13,110,464** | **3** |

The confirmation online subset accounts for 706 requests and 9,032,662 known
tokens **within** the runtime row, not in addition to it. The complete campaign
inventory retains three unknown-usage requests: one earlier generation failure
and the two confirmation HTTP failures. Known usage from successful requests
inside interrupted episodes remains included. No applicable currency bill is
available, so these are resource totals rather than a monetary estimate.

The final physical inventory contains 3,343 distinct attempts in the declared
campaign run roots: 1,759 development, diagnostic and consistency executions,
plus 1,584 independent-confirmation attempts. The thirty earlier native
source-construction episodes are outside those dated run roots and are retained
in the separate source category; they are not already included in 3,343.
All physical record paths are unique, while separately executed reruns still
count even when their contents match. This is a resource inventory; semantic
task-outcome validation is provided by the independent experiment audits.

The earlier [checkpoint 03](../results/efficiency-recovery-20261112/cost-inventory-confirmation-checkpoint03.json)
remains as a historical snapshot of 2,772 physical attempts, including 1,013
confirmation attempts and 571 pending slots. Its known token total is unchanged
in the final inventory because the remaining confirmation executions made no
model calls. Earlier snapshots and original attempts have not been overwritten.

## Subsequent balanced-normal coverage extension

The separately published [extension](normal-extension-progress-v1.md) adds 700
unique physical attempts after the completed inventory above. Its complete audit
and paired report record 49,193 environment steps, 6,706 public-state queries,
49 local continuations, and zero model calls/tokens. These attempts bring the
combined physical count to **4,043**, with the thirty earlier source-construction
episodes still outside that count. The known model-token total remains
13,110,464 with the same three historical unknown-usage requests. The original
3,343-attempt inventory is retained unchanged; the extension's explicit result
paths and hashes provide the additional 700 records, rather than rewriting an
earlier snapshot. Shared native-reference views incur no additional charge.
