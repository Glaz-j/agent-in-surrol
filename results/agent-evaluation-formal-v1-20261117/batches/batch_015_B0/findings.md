# batch_015_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 19 | 237,439 | 0 |
| direct | medium | 2 | 2 | 20 | 252,180 | 0 |
| direct | high | 2 | 2 | 21 | 267,886 | 0 |
| react | low | 2 | 2 | 23 | 289,844 | 0 |
| react | medium | 2 | 2 | 23 | 289,813 | 0 |
| react | high | 2 | 2 | 24 | 306,515 | 0 |
| cap | low | 2 | 2 | 2 | 22,020 | 0 |
| cap | medium | 2 | 2 | 2 | 22,521 | 0 |
| cap | high | 2 | 2 | 2 | 23,533 | 0 |
| codeact | low | 2 | 2 | 7 | 85,131 | 0 |
| codeact | medium | 2 | 2 | 8 | 97,601 | 0 |
| codeact | high | 2 | 2 | 8 | 108,847 | 0 |
| pyrua | low | 2 | 2 | 9 | 108,230 | 0 |
| pyrua | medium | 2 | 2 | 11 | 134,858 | 0 |
| pyrua | high | 2 | 2 | 12 | 154,776 | 0 |

## Accounting

- input_tokens: known subtotal 2,383,244; unknown records 0.
- cached_input_tokens: known subtotal 1,868,032; unknown records 0.
- output_tokens: known subtotal 17,950; unknown records 0.
- reasoning_output_tokens: known subtotal 2,219; unknown records 0.
- total_tokens: known subtotal 2,401,194; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 15 --out NEW_AUDIT.json
```
