# batch_030_B0

Attempted **30/30** planned episodes; confirmed native successes **29**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 14 | 162,687 | 0 |
| direct | medium | 2 | 2 | 14 | 162,679 | 0 |
| direct | high | 2 | 2 | 16 | 188,026 | 0 |
| react | low | 2 | 2 | 16 | 187,635 | 0 |
| react | medium | 2 | 2 | 16 | 187,588 | 0 |
| react | high | 2 | 2 | 18 | 213,926 | 0 |
| cap | low | 2 | 2 | 2 | 22,336 | 0 |
| cap | medium | 2 | 2 | 2 | 22,348 | 0 |
| cap | high | 2 | 2 | 2 | 22,989 | 0 |
| codeact | low | 2 | 2 | 6 | 69,045 | 0 |
| codeact | medium | 2 | 2 | 6 | 68,543 | 0 |
| codeact | high | 2 | 1 | 7 | 83,268 | 0 |
| pyrua | low | 2 | 2 | 8 | 93,269 | 0 |
| pyrua | medium | 2 | 2 | 8 | 93,635 | 0 |
| pyrua | high | 2 | 2 | 8 | 94,108 | 0 |

## Accounting

- input_tokens: known subtotal 1,659,352; unknown records 0.
- cached_input_tokens: known subtotal 1,149,568; unknown records 0.
- output_tokens: known subtotal 12,730; unknown records 0.
- reasoning_output_tokens: known subtotal 635; unknown records 0.
- total_tokens: known subtotal 1,672,082; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 30 --out NEW_AUDIT.json
```
