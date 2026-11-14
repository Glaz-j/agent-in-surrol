# Why continual V2 does not demonstrate skill accumulation

All 27 audited checkpoints retain the original deployment plan. None accepts an update; every stage records `no eligible improved development candidate`. The final 140/160 completion at every checkpoint therefore does not establish new learned capability.

| Branch | Stages | Accepted updates | Valid proposals | Invalid proposals | Provider errors | Known tokens | Unknown-token requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| joint | 9 | 0 | 4 | 5 | 0 | 184887 | 0 |
| fixed | 9 | 0 | 2 | 7 | 0 | 183514 | 0 |
| single | 9 | 0 | 4 | 4 | 1 | 158371 | 1 |

The [machine-readable explanation](rejection-explanation-001.json) verifies all 27 checkpoint hashes against the [complete audit](final-audit.json), preserves each rejection reason and reconciles token counts with the [final analysis](final-analysis.md).

The 16 invalid proposals fail submission validation; reasons include reused identifiers and invalid public API fields. The ten valid proposals still yield no accepted update under the frozen selection rule. This distinguishes proposal validity from useful learning without attributing all failures to one validator or algorithm component.

Rejected and failed requests remain in the cost ledger. No simulator execution or model request was added for this explanation. Later compiler/protocol revisions are separate studies and must be judged by their own complete audits.
