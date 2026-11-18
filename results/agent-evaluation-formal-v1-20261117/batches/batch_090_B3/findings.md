# batch_090_B3

Attempted **20/20** planned episodes; confirmed native successes **20**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | high | 4 | 4 | 11 | 119,654 | 0 |
| react | high | 4 | 4 | 18 | 199,666 | 0 |
| cap | high | 4 | 4 | 4 | 41,669 | 0 |
| codeact | high | 4 | 4 | 8 | 86,489 | 0 |
| pyrua | high | 4 | 4 | 10 | 107,394 | 0 |

## Accounting

- input_tokens: known subtotal 550,631; unknown records 0.
- cached_input_tokens: known subtotal 476,160; unknown records 0.
- output_tokens: known subtotal 4,241; unknown records 0.
- reasoning_output_tokens: known subtotal 645; unknown records 0.
- total_tokens: known subtotal 554,872; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 90 --out NEW_AUDIT.json
```
