# Search30 selection and feedback exposure

This is a published copy of a descriptive preparation artifact, not a method-result report.
Inputs are restricted to the immutable `archive-78ba27d-repair-v3-checkpoint30`
extract. No live final output, private simulator state, model call, simulation,
or selector execution is used. Runtime files and the archive are unchanged.

Recompute with existing Python, into a fresh output directory:

```powershell
python -B results/repair-development-v3-20261107/final/search-diagnostic/diagnose.py --archive PATH/archive-78ba27d-repair-v3-checkpoint30 --output results/repair-development-v3-20261107/final/search-diagnostic/recomputed
```

First extract Git commit `78ba27d8dbdf269f63cd946ab6406fbe2b0085ac` into the named
archive directory. The reader intentionally requires that basename. Output must
be a new immediate child of the directory containing the reader. Its legacy
error message says "ignored diagnostic directory"; this does not change the
path check when the verbatim reader is copied into this published package.

`diagnostic.json` contains all 60 pairwise selected7/probe overlaps,
six A1 signature/history/geometry summaries, twelve B3/B4 actual-request payload
measurements, per-case visible event counts, and 107 input byte hashes.
`diagnostic.md` provides compact tables. `qa.json` records independent
input-byte rechecks plus small set-overlap, null-denominator and missing-feature
denominator checks. No repair runtime module is imported.

The measured distinctions are:

- B3/B4 have identical selected7 and probe sets in all six task-round groups.
  PegTransfer round 1 uses distinct current incumbents; identical cases do not
  establish identical feedback.
- A1 has one unknown-arm/unlocated fallback among five known PegTransfer round 0
  failures. NeedleRegrasp both rounds and PegTransfer round 1 have no known
  failure, so those signature rates are null. The latter has current-policy
  history for only seven of the forty cases, not forty known successes.
- Frozen initial public features have no missing block across 120 cases and
  1,400 blocks. This does not establish that the geometry metric is informative.
- B3 deliberately supplies zero trace events. B4 supplies 14–18 visible events
  per seven-case payload. BiPegTransfer loses four additional window events per
  round to the 4,000-character per-case cap. A window already omits other source
  events; this is separately recorded and is not tokenizer-based truncation.

The reader checks manifest/selection/feedback hashes, case mappings, and exact
payload inclusion in raw request bytes. It does not rerun the selector, re-extract
feedback, or replace the existing independent episode and generation auditor.
The selected-case gate, full forty-case development bank, missing observations,
and unknown signature fields must remain distinct. No causal or generalization
claim follows from these tables.
