# batch_036_B0

Attempted **30/30** planned episodes; confirmed native successes **28**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 23 | 287,015 | 0 |
| direct | medium | 2 | 1 | 24 | 302,184 | 0 |
| direct | high | 2 | 2 | 24 | 299,504 | 0 |
| react | low | 2 | 2 | 26 | 328,298 | 0 |
| react | medium | 2 | 2 | 26 | 329,154 | 0 |
| react | high | 2 | 2 | 27 | 342,868 | 0 |
| cap | low | 2 | 2 | 2 | 22,878 | 0 |
| cap | medium | 2 | 2 | 2 | 23,309 | 0 |
| cap | high | 2 | 2 | 2 | 24,237 | 0 |
| codeact | low | 2 | 2 | 8 | 98,742 | 0 |
| codeact | medium | 2 | 2 | 9 | 115,519 | 0 |
| codeact | high | 2 | 1 | 10 | 131,970 | 0 |
| pyrua | low | 2 | 2 | 12 | 149,865 | 0 |
| pyrua | medium | 2 | 2 | 12 | 150,068 | 0 |
| pyrua | high | 2 | 2 | 12 | 151,376 | 0 |

## Accounting

- input_tokens: known subtotal 2,735,822; unknown records 0.
- cached_input_tokens: known subtotal 2,163,712; unknown records 0.
- output_tokens: known subtotal 21,165; unknown records 0.
- reasoning_output_tokens: known subtotal 2,107; unknown records 0.
- total_tokens: known subtotal 2,756,987; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 36 --out NEW_AUDIT.json
```
