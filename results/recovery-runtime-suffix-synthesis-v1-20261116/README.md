# Frozen runtime-conditioned recovery synthesis pilot

All 24 prerequisite native context/mask parity checks pass. This pilot freezes
three stateless generation requests, each requesting two recovery-body and
applicability-predicate pairs:

| Branch | Execution feedback | Runtime continuation input | Request bytes |
|---|---|---|---:|
| matched_context | Complete declared projection | Actual source sequence | 124,604 |
| matched_blind | Exactly the same feedback | Unknown mask; functions cannot read it | 124,603 |
| unfed_context | No outcomes, traces or empirical cost summaries | Actual source sequence | 24,160 |

All requests fit the unchanged 128,000-byte cap. The two matched user-message
payloads are identical. The no-outcome branch also excludes result-bearing
comparator prose. Four focused tests cover this separation, byte limits,
identifier-only schema constraints and rejection of runtime-context access in
the blind branch. No model request or native candidate execution has occurred
at this freeze.

Maximum generation cost: **three model/HTTP attempts**, no automatic retries or
manual output repair. Compile each accepted pair on all six source programs,
retaining every rejection and all token costs. The prospective primary native
screen has at most 288 attempts (six candidates x 48 development cases), with
no additional model calls; it requires a separate frozen execution manifest.

All candidates retain the full fixed-progress wrapper, native horizon and
repair limits. The stronger fixed comparator is 38/48. This study tests whether
runtime operation metadata and feedback help generated local recovery. It does
not yet establish recovery efficacy, independent-search stability, transfer,
source-variable repair or learned resume positions.

[Protocol and gates](../../docs/recovery-runtime-suffix-synthesis-v1.md) /
[Frozen requests and manifest](../../runs/recovery-runtime-suffix-synthesis-v1-20261116/manifest.json) /
[Complete interface qualification](../recovery-runtime-suffix-preflight-v1-20261116/README.md)
