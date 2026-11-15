# Correct the rejected regrasp command, preserving v1 evidence

V1's hand-written repair requested a 12 mm per-step cap; the documented native
maximum is 10 mm. Native `move_to` rejected this command before applying a
physical step. A recorded-response outer run can still finish after a rejected
Python cell, so transport completion is insufficient evidence of a valid repair.
All twelve v1 attempts, errors and costs remain immutable development evidence.

V2 changes only the repair-speed expression to the documented 10 mm cap, bounded
above by `0.01 * state.world_scale`. All source programs, cases, monitor predicate,
two binding policies, observation sites, per-stage move caps, two-invocation
limit, 14-step repair cap, four-step reserve and native 50-step horizon remain
as specified in [v1](recovery-grasp-repair-pilot-v1.md). Compile and freeze all six
applications before twelve new clean/fault attempts. No model calls or retries.
This is an explicitly charged revision, not replacement of v1 outcomes.

Prerequisites include complete v1 transport accounting and a separate audit of
all primitive exceptions and rejected tool responses. V2 must pass both the
native/physical comparison audit and the stricter program-runtime audit. A
rejected repair cannot be reported as an ineffective but valid physical policy.
Regression tests reproduce the original limit violation and run the complete
corrected approach/descent/closure/return sequence against a cap-enforcing
stub, checking the 14-step bound and four-step reserve. Native validation and
the real six-case matrix remain necessary; a stub is not evidence of recovery.

Results remain a hand-written comparator, not automatic synthesis, independent
discovery stability or source transfer. Report clean regressions, fault repairs,
paired-success costs and all revision costs before deciding the next model-based
recovery search.
