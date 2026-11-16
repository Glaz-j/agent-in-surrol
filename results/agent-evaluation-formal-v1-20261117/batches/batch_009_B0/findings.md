# batch_009_B0

Attempted **30/30** planned episodes; confirmed native successes **25**; unknown native verdicts **0**; infrastructure failures **1**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 19 | 229,172 | 0 |
| direct | medium | 2 | 2 | 20 | 242,924 | 0 |
| direct | high | 2 | 2 | 21 | 256,156 | 0 |
| react | low | 2 | 2 | 23 | 283,712 | 0 |
| react | medium | 2 | 2 | 23 | 283,680 | 0 |
| react | high | 2 | 2 | 24 | 297,527 | 0 |
| cap | low | 2 | 1 | 2 | 22,775 | 0 |
| cap | medium | 2 | 1 | 2 | 23,059 | 0 |
| cap | high | 2 | 1 | 2 | 24,413 | 0 |
| codeact | low | 2 | 1 | 5 | 45,091 | 1 |
| codeact | medium | 2 | 2 | 9 | 112,180 | 0 |
| codeact | high | 2 | 1 | 9 | 118,188 | 0 |
| pyrua | low | 2 | 2 | 10 | 121,922 | 0 |
| pyrua | medium | 2 | 2 | 10 | 121,364 | 0 |
| pyrua | high | 2 | 2 | 12 | 147,516 | 0 |

## Accounting

- input_tokens: known subtotal 2,310,279; unknown records 1.
- cached_input_tokens: known subtotal 1,709,568; unknown records 1.
- output_tokens: known subtotal 19,400; unknown records 1.
- reasoning_output_tokens: known subtotal 3,845; unknown records 1.
- total_tokens: known subtotal 2,329,679; unknown records 1.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 9 --out NEW_AUDIT.json
```
