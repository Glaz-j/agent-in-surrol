# batch_068_B2

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 6 | 6 | 22 | 247,010 | 0 |
| react | high | 6 | 6 | 31 | 353,223 | 0 |
| cap | high | 6 | 6 | 6 | 63,614 | 0 |
| codeact | high | 6 | 6 | 13 | 144,079 | 0 |
| pyrua | high | 6 | 6 | 18 | 202,542 | 0 |

## Accounting

- input_tokens: known subtotal 1,003,470; unknown records 0.
- cached_input_tokens: known subtotal 611,968; unknown records 0.
- output_tokens: known subtotal 6,998; unknown records 0.
- reasoning_output_tokens: known subtotal 747; unknown records 0.
- total_tokens: known subtotal 1,010,468; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 68 --out NEW_AUDIT.json
```
