# Batch 009 service interruption review

One registered attempt, `B0_NeedleRegrasp_s871009_codeact_low_r0`, terminated with `provider_error`. Its second client request returned HTTP 408 after 493.69 seconds. The error reports an upstream stream closing before `response.completed`; these client-visible records cannot identify the underlying upstream cause.

The first request completed and reported 10,710 total tokens. The second reported no usage. Its usage remains **unknown**, not zero. The environment had executed zero physical steps, with 50 steps remaining and native success false. This is a service-interrupted formal attempt; it is not replaced or interpreted as a completed failing control policy.

The dispatcher stopped after 23 of 30 registered attempts. Before continuation, one separate non-scene diagnostic requested only `OK` from the same Astra route at requested low effort. It returned HTTP 200 in about 2.97 seconds and reported 307 input plus 5 output tokens (312 total). This confirms a current response, not reliability for all subsequent long requests. The diagnostic is outside the formal 2,700-episode matrix and its cost is recorded separately.

The reviewed continuation covers only the seven never-attempted registered cases (indices 293–299). No attempted case is rerun, and no prompt, implementation, proxy setting, budget or analysis rule is changed. The continuation decision is timestamped and bound to the failed result and dispatch summary in `review.json`.

## Evidence

- `failed-request/`: byte-preserved client receipt and HTTP 408 body.
- `diagnostic/`: the single diagnostic request, response, claim, terminal receipt and accounting report; credentials are never stored in request bodies.
- `manifest.json`: exact SHA-256 hashes of this review's artifacts.
- The complete formal attempt and its surrounding cases belong to the batch 009 evidence archive when that batch is published; this review does not claim the batch is complete.

All costs include known usage only where usage exists. A future aggregate must retain the formal unknown-usage record and separate infrastructure-failure count. The diagnostic is operational evidence, not a benchmark success or a model-quality measurement.
