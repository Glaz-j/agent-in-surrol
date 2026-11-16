# CodeAct service-response and execution audit: 210-episode snapshot

Scope: the 42 CodeAct episodes in the first seven published B0 batches
(14 scene instances, three requested reasoning efforts). This is an exploratory
audit prompted by a received duplicate action sequence, not a preregistered
comparison or a complete benchmark result.

The [audit](audit.json) verifies the archived raw response content against the
assistant transcript, and the ordered complete `<execute>` blocks against the
saved executed Python cells. Each inspected member is bound to its sealed
result hash; archive receipts and the formal matrix are verified first.

| Observation | Episodes |
|---|---:|
| CodeAct episodes inspected | 42 |
| At least one response with multiple executable blocks | 18 |
| At least one response with byte-identical blocks | 5 |
| Response/transcript or block/cell mapping mismatch | 0 |

The five exact-repeat cases are:

| Task | Scene seed | Requested effort | Native outcome |
|---|---:|---|---|
| NeedleRegrasp | 871002 | high | Success |
| NeedleRegrasp | 871002 | low | Failure |
| NeedleRegrasp | 871003 | high | Success |
| ActiveTrack | 871004 | low | Success |
| PegTransfer | 871000 | high | Failure |

Multiple blocks are permitted and are not themselves a defect. Exact repetition
also occurs in successful episodes, so it is not a sufficient failure indicator.
For the PegTransfer-high failure, the [trace review](../agent-evaluation-formal-v1-20261117/batches/batch_006_B0/cause-review.md)
shows an already-held object being released during the repeated descent, followed
by exhaustion of the environment horizon. That sequence does not prove that
deduplication would have completed the task.

The payloads locate repetition at the service-response boundary, not in local
block extraction. They cannot distinguish model generation from upstream proxy
transformation. No runtime change, trial replacement or deduplication was made.

The subsequent [pinned proxy source review](proxy-source-review.md) confirms
that non-stream conversion concatenates upstream message text and discards
message boundaries. This explains why the downstream payload alone cannot
identify the origin of repeated blocks; it does not establish that conversion
caused the observed failures or change this audit's denominator.

Reproduce against the seven-batch release at commit `0cfba88da4` (later release
directories contain additional episodes and therefore produce a larger audit):

```powershell
python scripts/audit_agent_evaluation_codeact_blocks.py --protocol results/agent-evaluation-formal-v1-20261117/protocol.json --releases results/agent-evaluation-formal-v1-20261117 --out NEW_AUDIT.json
python -m unittest discover -s tests -p test_agent_evaluation_codeact_blocks.py -v
```

Use the audit script from this publication with that data snapshot. Five tests
distinguish repetition in received output from duplicate execution, transformed
transcripts, formatting-only similarity, and malformed block handling.
`protocol_sha256` is the registered semantic digest; `protocol_file_sha256` is
the exact input-file digest. Script and inspected evidence digests are recorded
in the JSON. Counts are descriptive; no significance test or method ranking is
derived from this selected intermediate snapshot.
