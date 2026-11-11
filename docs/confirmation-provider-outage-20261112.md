# Retained provider outage and offline continuation

The original frozen dispatcher stopped after two provider errors. Its execution
session is terminal, and both failed requests and all completed episode artifacts
remain in their original directories. No algorithm outcome is replaced.

- `NeedlePick_r0_s1000_position6_online`: the first model request returned HTTP
  502, before any physical action. Usage is unknown; this is not a demonstrated
  robot-policy failure.
- `ActiveTrack_r0_s1007_clean_online`: a valid first reply executed all 500 tracking
  steps and achieved backend success. The second request returned HTTP 503 with
  `auth_unavailable`, quoting the same upstream server error as the 502 response.
  The successful physical outcome and the unknown second-request usage are both
  retained. The error did not erase completed physical behavior.

The third partial audit records these two unresolved infrastructure outcomes and
308 otherwise validated episodes. It must not be presented as a complete clean
benchmark. The transport has not been changed and no failed request is silently
retried.

## Continue unaffected offline work

Before dispatch resumes, publish a continuation record binding the original
freeze, both fault directories' result/process hashes and the new offline-only
dispatcher. It visits the same original even/odd offline case lanes, skips only
already terminal valid offline records, and executes only unstarted cases through
the unchanged frozen episode entry point. Any offline fault stops this continuation.
It makes no model requests and cannot rerun the two online faults.

This is a recorded change in resource concurrency after an infrastructure stop,
not a change to the algorithm, source programs, seeds, task horizons or physical
interventions. Concurrent timings remain unsuitable for controlled latency
comparisons. The original four-lane dispatcher and its freeze remain unchanged.

Online work and disposition of the two provider-fault cases require a separate
explicit continuation record. The primary evidence will retain the original
attempts, including the already successful tracking episode. Any supplemental
attempt must have a distinct path and cost accounting; it cannot overwrite or
silently replace an original result.
