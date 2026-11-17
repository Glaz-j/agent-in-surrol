# batch_078_B2

Attempted **30/30** planned episodes; confirmed native successes **28**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 6 | 6 | 37 | 454,105 | 0 |
| react | high | 6 | 6 | 44 | 528,848 | 0 |
| cap | high | 6 | 4 | 6 | 66,952 | 0 |
| codeact | high | 6 | 6 | 18 | 216,484 | 0 |
| pyrua | high | 6 | 6 | 22 | 257,648 | 0 |

## Accounting

- input_tokens: known subtotal 1,510,684; unknown records 0.
- cached_input_tokens: known subtotal 1,056,384; unknown records 0.
- output_tokens: known subtotal 13,353; unknown records 0.
- reasoning_output_tokens: known subtotal 2,774; unknown records 0.
- total_tokens: known subtotal 1,524,037; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 78 --out NEW_AUDIT.json
```
