# Stopped replay: unchanged experiments and a JSON-key comparison error

The first continuation terminated with exit code 1 while comparing the saved
seed history. The engine used integer dictionary keys; JSON persisted them as
strings. The replay adapter compared Python objects before normalizing their
JSON representation, so it rejected equivalent content.

The [failure audit](failure-audit.json) verifies all 17,889 previous file anchors
without a changed byte. It independently reconstructs the seed history from its
paired records and confirms equality after JSON serialization. Claim counts
remain 2,851 native attempts and 73 model requests: **zero new native attempts
and zero new model requests** were made by this stopped continuation.

Two previously pending native claims were settled as runtime errors. Their
inner results are preserved, but their unobserved outer process exits remain
invalid; no success is inferred from them. All prior settled receipts are
unchanged. The [updated ledgers](settled-budgets.json) have no pending claims.

The correction and seven passing adapter tests are described in
[the v2 protocol](../../docs/recovery-search-resumption-v2.md). A separate frozen
continuation manifest is required before further execution. This audit is an
infrastructure/accounting result, not a completed search or a benchmark gain.
