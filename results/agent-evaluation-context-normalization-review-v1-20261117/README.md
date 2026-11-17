# Audit-only B1 context normalization correction

The complete batch-053 audit initially passed within-batch checks, then the
cross-batch aggregate rejected five MisOrient 871002 contexts. The difference
was the task-card instruction's Python `repr` quotation delimiter. The
registered rewrite includes `endoscope's`, so its authoritative line uses
double quotes; the original instruction uses single quotes. Replacing only
the instruction substring left those delimiters different.

The auditor now restores the exact registered authoritative line, including
its representation, before replacing remaining wording occurrences. It
requires exactly one matching authoritative instruction line. State, scoring,
runtime and physical pairing checks remain in place. Twenty registered
wordings are covered by regression tests, including negative checks for
changed state/scoring and missing, changed or duplicate authoritative lines.
The targeted campaign, amendment, outcome and normalization test run passed
25 tests without a model request.

[review.json](review.json) binds the before/after auditor and audit hashes.
[before-audit.json](before-audit.json) preserves the original **unpublished**
batch-053 audit. The corrected audit is in the
[batch release](../agent-evaluation-formal-v1-20261117/batches/batch_053_B1/audit.json).
Only the auditor source identity and five normalized context hashes differ;
the complete raw evidence archive is byte-identical, with SHA256
`dee428301cee01134b6468b166d2e6a8b9c3c71d44c541729177ea13004fad9e`.

A result/prompt-hash-verified regression check across all 1,620 attempts finds
1,619 available contexts and one retained unavailable startup context. All
1,589 previously published available contexts remain identical, as do 25
additional batch-053 contexts. Only the five MisOrient wording contexts change,
and each corrected value matches its same-scene B0 context. No physical or
runtime hash changes.

This correction changes analysis validation only. The frozen protocol,
wordings shown to agents, initial states, generated programs, native outcomes,
model route, method mechanisms, schedule and budgets remain unchanged. No
formal attempt was rerun or replaced. The original protocol and effective
generation-source validation still pass. Earlier published batches and
analysis snapshots remain immutable.
