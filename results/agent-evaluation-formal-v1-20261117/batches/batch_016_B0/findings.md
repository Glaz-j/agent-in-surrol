# batch_016_B0

Attempted **30/30** planned episodes; confirmed native successes **28**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 18 | 226,550 | 0 |
| direct | medium | 2 | 2 | 19 | 241,715 | 0 |
| direct | high | 2 | 2 | 21 | 269,110 | 0 |
| react | low | 2 | 2 | 22 | 279,360 | 0 |
| react | medium | 2 | 2 | 22 | 279,388 | 0 |
| react | high | 2 | 2 | 23 | 296,895 | 0 |
| cap | low | 2 | 2 | 2 | 22,048 | 0 |
| cap | medium | 2 | 1 | 2 | 22,340 | 0 |
| cap | high | 2 | 1 | 2 | 23,050 | 0 |
| codeact | low | 2 | 2 | 8 | 100,786 | 0 |
| codeact | medium | 2 | 2 | 8 | 99,837 | 0 |
| codeact | high | 2 | 2 | 9 | 117,747 | 0 |
| pyrua | low | 2 | 2 | 9 | 110,260 | 0 |
| pyrua | medium | 2 | 2 | 8 | 97,991 | 0 |
| pyrua | high | 2 | 2 | 10 | 126,125 | 0 |

## Accounting

- input_tokens: known subtotal 2,296,966; unknown records 0.
- cached_input_tokens: known subtotal 1,766,528; unknown records 0.
- output_tokens: known subtotal 16,236; unknown records 0.
- reasoning_output_tokens: known subtotal 1,970; unknown records 0.
- total_tokens: known subtotal 2,313,202; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 16 --out NEW_AUDIT.json
```
