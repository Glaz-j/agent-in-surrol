# Batch 081 service interruption review

The registered attempt `B2_NeedleRegrasp_s871000_react_high_r0` terminated with `provider_error`. Its eleventh request returned HTTP 408 after 3.565 seconds. The response reports a stream disconnected before `response.completed`; the client-visible evidence cannot identify the underlying upstream cause.

The first ten requests completed and reported 123,887 total tokens: 123,175 input (100,096 cached) and 712 output, including 241 reported reasoning tokens. The failed request reported no usage, which remains unknown. The environment had executed 22 of 50 steps. The last sampled state shows receiver arm 1 holding the needle after donor opening, with native completion false. This service interruption does not establish whether the unfinished policy would succeed or fail.

The dispatcher stopped after eight of 30 cases. All 407 files in the eight attempted case subtrees were sealed before continuation. One separate non-scene diagnostic requested only `OK` from the same Astra route at requested high effort. It returned HTTP 200 in 3.670 seconds and reported 307 input plus 5 output tokens (312 total). This operational cost is separate from the formal 2,700 attempts; a successful short response does not establish reliability of later long requests.

The reviewed continuation covers only the 22 never-attempted registered cases, indices 2428 through 2449. No attempted case is rerun, and no prompt, implementation, proxy setting, budget or analysis rule changes. The failed attempt and its executed side effects remain in the formal evidence. Subsequent infrastructure stops still require individual review.

`failed-request/` preserves the client receipt and HTTP body. `diagnostic/` preserves the single probe request, response, claim, receipt and accounting. `review.json` binds the decision to the dispatch, failed result, diagnostic and sealed-prefix hashes. `manifest.json` hashes the published review artifacts. Complete attempt evidence is published with batch 081 after its remaining registered cases finish.
