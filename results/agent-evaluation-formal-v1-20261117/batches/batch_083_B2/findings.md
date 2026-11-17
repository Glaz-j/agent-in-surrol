# batch_083_B2

Attempted **20/20** planned episodes; confirmed native successes **20**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 4 | 4 | 23 | 268,769 | 0 |
| react | high | 4 | 4 | 31 | 367,184 | 0 |
| cap | high | 4 | 4 | 4 | 44,226 | 0 |
| codeact | high | 4 | 4 | 9 | 102,662 | 0 |
| pyrua | high | 4 | 4 | 17 | 199,914 | 0 |

## Accounting

- input_tokens: known subtotal 975,132; unknown records 0.
- cached_input_tokens: known subtotal 652,544; unknown records 0.
- output_tokens: known subtotal 7,623; unknown records 0.
- reasoning_output_tokens: known subtotal 949; unknown records 0.
- total_tokens: known subtotal 982,755; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 83 --out NEW_AUDIT.json
```
