# Autonomous recovery-library comparison

The earlier 18 helper evaluations started at explicitly selected failed native
checkpoints and replayed fixed primitive suffixes. This experiment tests whether
the helpers work when a complete program detects its own alarm and then resumes
its original Python continuation. No failure label, seed, intervention name or
expert action is supplied to the runtime selector or helper generator.

The new `repro/library_runtime` package leaves all previously frozen packages
unchanged. Its identity binds those dependencies, its own sources, and the
six-step helper guard. Before any development deployment, six parity cases on
source-one programs and development seed 3 must reproduce the exact actions,
initial observations, outcomes and step counts of the existing deployment
runtime: P0 and handwritten recovery on NeedlePick, PegTransfer and BiPegTransfer.
Failure of the original program remains a valid parity outcome.

The development matrix is fixed before execution:

* Three reviewed tasks: NeedlePick, PegTransfer, BiPegTransfer.
* Both transferred source cohorts: native seed-one and seed-two programs.
* Development scene seed 3, under position6, long attenuation and strong attenuation.
* Four arms: handwritten bounded continuation, generated library replicate 0,
  generated library replicate 1, and a newly generated helper at each live alarm.

This is 72 episodes on 18 paired scenes. All conditions are retained regardless
of whether the parent succeeds. All arms use original motion parameters and
guarded contact checkpoints, the same successor-aware alarm and at most two
interventions. Each intervention has at most six physical steps and preserves
two remaining steps for the program. The handwritten rule retains its already
reviewed five-step cap within that shared upper bound; this difference is stated
rather than silently changing its baseline. A host guard limits actual physics
steps even if a generated helper catches an exception. Step-limit violations
are algorithm failures and their costs remain in the result.

Library retrieval is task-indexed, without outcome-adaptive ranking. Both banks
are the already generated and audited three-task libraries; both are evaluated,
with no choice of the best replicate. Their original source-zero provenance is
retained when transferred to source-one/two programs. This is a straightforward
retrieval baseline, not a learned retrieval mechanism or a novelty claim.

The fresh arm calls Astra only after a live alarm. It receives the actual native
conversation, current public state, last motion and unexecuted program. Its one
`recover(ctx)` helper passes the existing candidate checker and helper signature
check. Model, reasoning effort and output-token cap match the campaign settings.
Every request is archived with its provider response and usage; invalid helpers
consume their call and terminate without regeneration. There are at most two
calls per episode. Provider faults stop the suite for inspection. No generated
helper may change the task horizon or backend success predicate.

The original program resumes after each helper; the suffix is not an archived
primitive replay. Queries and variables in that program execute normally. Helpers
use a shared Python namespace and define `recover`; this interface is explicit.
All helper code, context, trace intervals, physical steps and exceptions are
retained. Full-task success, algorithm validity, Python failures and cost are
reported separately. Construction costs for both existing banks are included
once in the campaign ledger; fresh generation is charged to its actual episode.

The entire comparison is development work. It will inform algorithm selection
before independent scene seeds are opened; it cannot itself confirm generalization.

All six parity episodes pass the final artifact audit, including exact physical
actions. P0 succeeds 2/3 and handwritten recovery 3/3, matching the existing
deployment records. The first checker incorrectly compared the Windows audit
environment's live native identity with the WSL execution identity. The corrected
checker validates source identity against the archived execution manifest; the
initial failed report is retained and no simulation was resampled. Four runtime
unit tests cover unchanged P0, suffix resumption, two-intervention limits, guard
restoration and charged termination of an invalid freshly generated signature.
