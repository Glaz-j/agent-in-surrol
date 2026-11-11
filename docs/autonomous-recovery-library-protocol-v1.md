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

The 72-case suite is now running. In its first two fresh-helper attempts, the
candidate checker rejected generator expressions. The existing libraries were
generated with explicit static-check limitations in their prompt; the first live
fresh prompt states the helper signature and API restrictions but omits that
detailed list. All 72 declared cases will remain in the record. Before comparing
generation strategies substantively, add a separately versioned fresh arm on all
18 declared scenes, with the same explicit static contract as library generation.
This is an interface-information control, not replacement samples for failed
cases. Its construction and execution costs must also be counted.

The explicit-contract control is implemented separately in
`repro/library_contract_runtime`, binding the frozen original runtime as a
dependency. It changes only the fresh generation prompt, inserting the same
versioned static-check contract used during library generation. Six additional
P0/handwritten parity episodes reproduce all physical actions. Its eighteen
fresh-helper episodes are now running; the original 72-case comparison continues.

The first partial autonomous deployment audit compared Python literal `repr`
strings after JSON serialization, incorrectly distinguishing tuple-valued public
states from their JSON arrays. The corrected audit verifies the exact helper
definition, parses the sole `recover(...)` invocation and compares its literal
argument after canonical JSON conversion. A regression test rejects altered
coordinates and extra statements. The failed partial audit is retained; the
next audit validates all sixteen then-complete episodes without errors.

## Final paired outcome

All 72 original deployments and all 18 explicit-contract fresh deployments are
complete and pass their artifact audits. All eighteen handwritten controls also
match the physical actions of their earlier screened recovery counterparts.

| Arm | Source 1 | Source 2 | Online calls | Online tokens |
|---|---:|---:|---:|---:|
| Handwritten continuation | 9/9 | 9/9 | 0 | 0 |
| Library replicate 0 | 6/9 | 9/9 | 0 | 0 |
| Library replicate 1 | 6/9 | 9/9 | 0 | 0 |
| Fresh, initial prompt | 3/9 | 7/9 | 8 | 120,579 |
| Fresh, explicit checker contract | 9/9 | 9/9 | 10 | 166,224 |

The two banks additionally cost 42,460 and 42,428 construction tokens,
respectively (three calls each). Both fail on the three source-one NeedlePick
scenes: the learned helper is specific to an open-jaw grasp approach, whereas
the live alarm is an unfinished closed-jaw movement. It correctly declines that
out-of-scope intervention, but the resulting program fails. Task-only retrieval
does not cover this phase shift. Both banks take 606 steps on their fifteen
common successes with handwritten recovery, versus handwritten's 604.

All eight original fresh requests were rejected by static candidate validation;
these are interface failures, not evidence of inadequate robot recovery logic.
Supplying the explicit contract removes those observed rejections. Corrected
fresh recovery matches handwritten success but uses 730 versus 723 physical
steps across all eighteen successes, plus the reported online inference. This
screen supports keeping bounded handwritten continuation in the selected core;
it does not establish an advantage for a generated bank or fresh helper.

The complete paired report is `library-runtime-paired-final.json`. No outcomes
were substituted after failures, and construction plus all failed requests
remain in the campaign cost ledger.
