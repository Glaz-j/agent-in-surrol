# batch_034_B0

Attempted **30/30** planned episodes; confirmed native successes **29**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 9 | 102,994 | 0 |
| direct | medium | 2 | 2 | 10 | 115,476 | 0 |
| direct | high | 2 | 2 | 10 | 115,493 | 0 |
| react | low | 2 | 2 | 11 | 126,820 | 0 |
| react | medium | 2 | 2 | 12 | 139,452 | 0 |
| react | high | 2 | 2 | 14 | 164,534 | 0 |
| cap | low | 2 | 2 | 2 | 21,485 | 0 |
| cap | medium | 2 | 2 | 2 | 21,466 | 0 |
| cap | high | 2 | 2 | 2 | 21,901 | 0 |
| codeact | low | 2 | 2 | 5 | 55,313 | 0 |
| codeact | medium | 2 | 2 | 5 | 55,584 | 0 |
| codeact | high | 2 | 1 | 5 | 57,422 | 0 |
| pyrua | low | 2 | 2 | 6 | 68,001 | 0 |
| pyrua | medium | 2 | 2 | 6 | 68,264 | 0 |
| pyrua | high | 2 | 2 | 6 | 68,573 | 0 |

## Accounting

- input_tokens: known subtotal 1,194,779; unknown records 0.
- cached_input_tokens: known subtotal 754,432; unknown records 0.
- output_tokens: known subtotal 7,999; unknown records 0.
- reasoning_output_tokens: known subtotal 451; unknown records 0.
- total_tokens: known subtotal 1,202,778; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 34 --out NEW_AUDIT.json
```
