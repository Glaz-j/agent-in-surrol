# batch_050_B1

Attempted **30/30** planned episodes; confirmed native successes **25**; unknown native verdicts **1**; infrastructure failures **1**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 6 | 6 | 74 | 941,363 | 0 |
| react | high | 6 | 6 | 79 | 1,009,775 | 0 |
| cap | high | 6 | 5 | 6 | 72,353 | 0 |
| codeact | high | 6 | 2 | 24 | 320,827 | 0 |
| pyrua | high | 6 | 6 | 34 | 430,425 | 0 |

## Accounting

- input_tokens: known subtotal 2,749,602; unknown records 0.
- cached_input_tokens: known subtotal 2,152,448; unknown records 0.
- output_tokens: known subtotal 25,141; unknown records 0.
- reasoning_output_tokens: known subtotal 4,417; unknown records 0.
- total_tokens: known subtotal 2,774,743; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 50 --out NEW_AUDIT.json
```
