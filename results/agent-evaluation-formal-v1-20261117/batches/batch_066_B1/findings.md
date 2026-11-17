# batch_066_B1

Attempted **20/20** planned episodes; confirmed native successes **20**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 4 | 4 | 12 | 132,349 | 0 |
| react | high | 4 | 4 | 16 | 178,672 | 0 |
| cap | high | 4 | 4 | 4 | 42,019 | 0 |
| codeact | high | 4 | 4 | 8 | 88,280 | 0 |
| pyrua | high | 4 | 4 | 11 | 120,388 | 0 |

## Accounting

- input_tokens: known subtotal 558,333; unknown records 0.
- cached_input_tokens: known subtotal 293,760; unknown records 0.
- output_tokens: known subtotal 3,375; unknown records 0.
- reasoning_output_tokens: known subtotal 233; unknown records 0.
- total_tokens: known subtotal 561,708; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 66 --out NEW_AUDIT.json
```
