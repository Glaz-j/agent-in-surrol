# JSON-faithful replay of the stopped search continuation

This revision retains the physical/model accounting and original schedule in
[v1](recovery-search-resumption-v1.md). It corrects an adapter-only comparison
error; the frozen search algorithm and native executor are unchanged.

The first continuation reconciled the two explicitly invalid outer receipts,
then stopped with exit code 1 at `learning/seed/histories.json`. The original
engine constructs histories with integer keys 0, 1, 2; JSON persists those keys
as strings. Comparing the decoded file directly to the in-memory object
therefore rejected a faithful replay. No previously written artifact was
overwritten. This error is separate from the earlier lost process receipts.

Normalize proposed values using the same JSON constraints as `write_new`, then
compare canonical digests. This permits JSON's numeric-key conversion while
still rejecting changed list order, outcomes, costs, numbers, and boolean versus
numeric substitutions. Retain every existing file byte-for-byte. Regression
tests cover numeric keys, type/value mismatches and reconstruction of the real
seed history from its recorded paired evidence without executing any episode.

Prepare a new continuation directory, never rerun the reconciled v1 directory.
Its manifest binds this revision, the stopped previous manifest/reconciliation,
all current source-search anchors and updated ledger snapshots. The previous
process records remain explicitly invalid and retain their original provenance.
The new snapshot has no pending claims; it grants no additional budget. Require
no live source-search owner and the original exclusive suite lock as before.
Publish the revision and new manifest before invoking the remaining schedule.

The first continuation's command, terminal status and ledger accounting are
retained in a separate failure audit. A completed replay remains subject to the
original full-search audit: infrastructure failures are not silently converted
into valid experiments, and the original automatic expansion gate stays closed
if its all-valid condition is not met.
