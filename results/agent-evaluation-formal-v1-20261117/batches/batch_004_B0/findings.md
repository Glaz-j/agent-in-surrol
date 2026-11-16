# batch_004_B0

Attempted **30/30** planned episodes; confirmed native successes **22**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 24 | 298,770 | 0 |
| direct | medium | 2 | 2 | 24 | 298,732 | 0 |
| direct | high | 2 | 2 | 24 | 298,869 | 0 |
| react | low | 2 | 2 | 26 | 326,691 | 0 |
| react | medium | 2 | 2 | 26 | 326,757 | 0 |
| react | high | 2 | 2 | 29 | 368,920 | 0 |
| cap | low | 2 | 0 | 2 | 23,307 | 0 |
| cap | medium | 2 | 0 | 2 | 23,598 | 0 |
| cap | high | 2 | 0 | 2 | 26,122 | 0 |
| codeact | low | 2 | 1 | 10 | 126,575 | 0 |
| codeact | medium | 2 | 1 | 11 | 140,766 | 0 |
| codeact | high | 2 | 2 | 12 | 161,241 | 0 |
| pyrua | low | 2 | 2 | 12 | 149,757 | 0 |
| pyrua | medium | 2 | 2 | 12 | 149,553 | 0 |
| pyrua | high | 2 | 2 | 12 | 152,020 | 0 |

## Accounting

- input_tokens: known subtotal 2,845,360; unknown records 0.
- cached_input_tokens: known subtotal 2,183,804; unknown records 0.
- output_tokens: known subtotal 26,318; unknown records 0.
- reasoning_output_tokens: known subtotal 6,514; unknown records 0.
- total_tokens: known subtotal 2,871,678; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 4 --out NEW_AUDIT.json
```
