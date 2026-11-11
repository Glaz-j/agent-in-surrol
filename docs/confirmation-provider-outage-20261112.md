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

## Continue unopened online cases

A separate published online continuation retains the same two fault IDs and
does not retry them. It resumes only unstarted cases in their original even/odd
online lanes through the unchanged frozen episode. The first such requests also
test whether the transient provider outage has cleared; their outcomes and costs
remain actual benchmark attempts, with no unaccounted diagnostic requests. Any
new provider fault stops online dispatch for another explicit inspection.

The online continuation uses a separate lock for the disjoint online case
directories while the offline continuation holds the root lock. Thus the
original combined dispatcher cannot concurrently claim the same matrix. This
restores the original maximum of two offline and two online workers. The two
original faults remain unresolved for statistical reporting; a complete final
analysis is not yet permitted.

The first resumed native request sequence (`NeedlePick_r0_s1008_clean_online`)
completed normally with four model calls; the resumed periodic-control episode
also completed with two calls. This verifies live inference after the outage,
not merely availability of the model catalog. Both continuation processes are
running. The two retained provider-fault attempts still require an explicit
statistical disposition and, if used, a separately labeled supplemental follow-up.

## Reporting disposition after inspection

The [explicit reporting addendum](confirmation-infrastructure-disposition-v1.md)
now defines how these original faults remain in the full denominator. It binds
their published hashes, distinguishes artifact completeness from a clean run,
retains the already achieved tracking endpoint, and labels the unobserved
NeedlePick policy endpoint as unknown. Online comparisons describe observed
service-inclusive completion and show unknown-endpoint sensitivity bounds.
Primary offline factorial comparisons are unchanged. Known request usage inside
a partially unknown episode is retained. This disposition does not authorize a
rerun or replace either original attempt.
