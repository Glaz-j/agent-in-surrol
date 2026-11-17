# batch_081_B2

Attempted **30/30** planned episodes; confirmed native successes **26**; unknown native verdicts **0**; infrastructure failures **1**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 6 | 6 | 58 | 698,782 | 0 |
| react | high | 6 | 5 | 63 | 749,369 | 1 |
| cap | high | 6 | 5 | 6 | 70,490 | 0 |
| codeact | high | 6 | 4 | 22 | 266,631 | 0 |
| pyrua | high | 6 | 6 | 35 | 427,699 | 0 |

## Accounting

- input_tokens: known subtotal 2,193,100; unknown records 1.
- cached_input_tokens: known subtotal 1,637,248; unknown records 1.
- output_tokens: known subtotal 19,871; unknown records 1.
- reasoning_output_tokens: known subtotal 4,038; unknown records 1.
- total_tokens: known subtotal 2,212,971; unknown records 1.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 81 --out NEW_AUDIT.json
```
