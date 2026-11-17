# Complete B0 CodeAct received-block audit

This descriptive audit covers all **300 CodeAct attempts** in the complete
1,500-episode normal panel: 100 shared scenes at each requested reasoning level.
The data release is the fifty-batch snapshot at `28b4fee3e4`. It does not include
B1/B2/B3 or add any model request, replay or policy modification.

## Counts

| Requested effort | Attempts | Multi-block responses in episode | Identical blocks within response in episode | Duplicate episodes that succeed | Duplicate episodes without completion | All native successes |
|---|---:|---:|---:|---:|---:|---:|
| low | 100 | 30 | 11 | 8 | 3 | 94/100 |
| medium | 100 | 35 | 5 | 4 | 1 | 97/100 |
| high | 100 | 63 | 24 | 16 | 8 | 89/100 |

Across all levels, 128 episodes contain more than one execute block in a
response. Forty contain byte-identical blocks within at least one response:
28 succeed and 12 do not complete. These counts include read-only observations
as well as physical commands. They do not establish that repetition caused
a failure, that every multi-block response is repeated, or that every repeated
command consumes environment steps. Similar source forms are not counted as
byte-identical. No counterfactual deduplication was tested.

## Source-boundary accounting

The completed text responses, saved assistant transcript and executed cells
match in order in every available comparison; there are **zero mapping
mismatches**. This identifies repetition at the received-service boundary
rather than an extra execution inserted by the local executor. It does not
distinguish upstream model generation from proxy message concatenation. The
[pinned proxy source review](../agent-evaluation-codeact-block-audit-210-v1-20261117/proxy-source-review.md)
remains applicable as a source-level ambiguity, without proving its origin.

All 903 submitted CodeAct request receipts are retained: 902 completed text
responses and one HTTP error response. The interrupted
`B0_NeedleRegrasp_s871009_codeact_low_r0` episode has incomplete response
coverage. Its completed prefix remains auditable; its error body is recorded
separately and is not converted to an empty assistant answer. The
[service review](../agent-evaluation-service-review-batch009-v1-20261117/README.md)
preserves its unknown provider usage. All 300 B0 episodes have a saved agent
transcript; future startup failures without one are explicitly marked mapping
unavailable rather than treated as successful empty mappings.

## Evidence and reproduction

- [audit.json](audit.json) binds all inspected archive/member hashes, request indices, mapping flags and coverage states.
- The ten analytical tests cover duplication versus execution mismatch, nonidentical code, malformed tags, provider errors, missing responses and unavailable transcripts.
- Regression against the historical 42-episode CodeAct audit preserves every shared mapping/count field and all previously inspected member hashes. The old artifact remains immutable.

Run the committed v2 auditor against exactly the fifty-batch data release:

```bash
python scripts/audit_agent_evaluation_codeact_blocks.py \
  --protocol results/agent-evaluation-formal-v1-20261117/protocol.json \
  --releases PATH_TO_FIFTY_BATCH_RELEASE \
  --out NEW_AUDIT.json
python -m unittest tests.test_agent_evaluation_codeact_blocks -v
```

The [paper workspace](../../paper/evaluation/README.md) records the current PDF
snapshot. Its embedded first response-audit vignette retains the original
210-campaign-episode scope; these expanded B0 counts are supplementary evidence
for the final manuscript. Full-suite source-boundary statistics still require
all registered panels.
