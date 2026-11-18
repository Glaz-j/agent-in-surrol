# batch_086_B3

Attempted **30/30** planned episodes; confirmed native successes **27**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 6 | 6 | 64 | 812,979 | 0 |
| react | high | 6 | 6 | 75 | 957,955 | 0 |
| cap | high | 6 | 4 | 6 | 72,880 | 0 |
| codeact | high | 6 | 6 | 28 | 382,267 | 0 |
| pyrua | high | 6 | 5 | 35 | 448,468 | 0 |

## Accounting

- input_tokens: known subtotal 2,647,496; unknown records 0.
- cached_input_tokens: known subtotal 2,325,888; unknown records 0.
- output_tokens: known subtotal 27,053; unknown records 0.
- reasoning_output_tokens: known subtotal 7,322; unknown records 0.
- total_tokens: known subtotal 2,674,549; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 86 --out NEW_AUDIT.json
```
