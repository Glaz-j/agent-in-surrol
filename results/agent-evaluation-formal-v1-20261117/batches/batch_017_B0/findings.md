# batch_017_B0

Attempted **30/30** planned episodes; confirmed native successes **21**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 23 | 284,674 | 0 |
| direct | medium | 2 | 1 | 22 | 271,162 | 0 |
| direct | high | 2 | 2 | 25 | 312,827 | 0 |
| react | low | 2 | 1 | 28 | 354,674 | 0 |
| react | medium | 2 | 2 | 26 | 326,152 | 0 |
| react | high | 2 | 2 | 28 | 356,479 | 0 |
| cap | low | 2 | 0 | 2 | 23,127 | 0 |
| cap | medium | 2 | 0 | 2 | 23,752 | 0 |
| cap | high | 2 | 0 | 2 | 25,750 | 0 |
| codeact | low | 2 | 1 | 10 | 127,009 | 0 |
| codeact | medium | 2 | 2 | 11 | 134,374 | 0 |
| codeact | high | 2 | 2 | 11 | 144,317 | 0 |
| pyrua | low | 2 | 2 | 14 | 178,910 | 0 |
| pyrua | medium | 2 | 2 | 12 | 150,476 | 0 |
| pyrua | high | 2 | 2 | 12 | 151,951 | 0 |

## Accounting

- input_tokens: known subtotal 2,839,369; unknown records 0.
- cached_input_tokens: known subtotal 2,207,744; unknown records 0.
- output_tokens: known subtotal 26,265; unknown records 0.
- reasoning_output_tokens: known subtotal 6,602; unknown records 0.
- total_tokens: known subtotal 2,865,634; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 17 --out NEW_AUDIT.json
```
