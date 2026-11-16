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
the blind branch.

## Settled generation results

All three requests have settled and passed the complete accounting audit:

| Branch | Original result | Known tokens |
|---|---|---:|
| matched_context | Complete tool response rejected by monitor scope validation | 63,708 |
| matched_blind | ReadTimeout after 300 seconds; no returned candidate | Unknown |
| unfed_context | Complete tool response rejected by monitor scope validation | 11,905 |

Total: **three HTTP attempts, 75,613 known tokens plus one unknown token cost,
zero native attempts, zero automatic retries**. The original checker accepted
zero requests. Both returned pairs use list-comprehension iteration variables
that the inherited monitor checker incorrectly classifies as undeclared inputs.
All original statuses, responses and costs remain unchanged.

A [separate post-generation scope correction](../../docs/recovery-runtime-suffix-scope-correction-v1.md)
revalidates the exact returned code without new model calls or edits to generated
bodies/predicates. Compilation and native efficacy remain separate stages. The
missing blind output cannot supply a context treatment comparison.

[Complete original generation audit](final-audit.json).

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
