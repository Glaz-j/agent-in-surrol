# batch_028_B0

Attempted **30/30** planned episodes; confirmed native successes **27**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 19 | 230,627 | 0 |
| direct | medium | 2 | 2 | 19 | 230,600 | 0 |
| direct | high | 2 | 2 | 20 | 243,341 | 0 |
| react | low | 2 | 2 | 21 | 257,265 | 0 |
| react | medium | 2 | 2 | 21 | 257,356 | 0 |
| react | high | 2 | 2 | 22 | 269,681 | 0 |
| cap | low | 2 | 1 | 2 | 22,758 | 0 |
| cap | medium | 2 | 1 | 2 | 22,940 | 0 |
| cap | high | 2 | 1 | 2 | 24,421 | 0 |
| codeact | low | 2 | 2 | 8 | 96,017 | 0 |
| codeact | medium | 2 | 2 | 9 | 107,079 | 0 |
| codeact | high | 2 | 2 | 9 | 122,336 | 0 |
| pyrua | low | 2 | 2 | 10 | 122,164 | 0 |
| pyrua | medium | 2 | 2 | 10 | 121,321 | 0 |
| pyrua | high | 2 | 2 | 10 | 122,607 | 0 |

## Accounting

- input_tokens: known subtotal 2,231,242; unknown records 0.
- cached_input_tokens: known subtotal 1,606,528; unknown records 0.
- output_tokens: known subtotal 19,271; unknown records 0.
- reasoning_output_tokens: known subtotal 3,620; unknown records 0.
- total_tokens: known subtotal 2,250,513; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 28 --out NEW_AUDIT.json
```
