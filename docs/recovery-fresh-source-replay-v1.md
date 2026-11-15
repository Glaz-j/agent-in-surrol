# Fresh-source replay qualification

Freeze all six programs in the two new development bundles (sources 100 and
101, generation scene seeds 4100 and 4101). Replay each unchanged response
sequence once in its original scene, including the source whose refresh slice
is unsupported. No selection by compilation support or success, no replacements,
no additional model calls. Reserve six native rollouts and zero model calls.

Use the unchanged native recorded-response worker through the new, independently
verified source-schema dispatcher. The displacement adapter receives a zero
delta at step 6; it may record observations but must not change physics.

Qualification requires complete accounting and valid native execution for all
six attempts. Compare each with its acquisition episode: initial scene and
observation hashes; environment success and physical steps; and the entire
primitive-call ledger after removing only started_at and elapsed_s. Preserve
arguments, call order, outcomes, errors, and summaries. Source acquisition did
not record every low-level action, so this check is primitive-ledger parity,
not a claim of measured low-level trajectory equality.

The audit also reconstructs the six original program artifacts, checks source
provenance, native response dispatch, immutable jobs/receipts and costs. Invalid
or divergent attempts remain in the denominator. A failed qualification blocks
recovery transfer claims; investigate without silently replacing the attempt.

This is source-integration qualification, not recovery evaluation or independent
held-out generalization. All six sources remain development material. Existing
source validators, generation evidence and completed recovery studies stay fixed.
