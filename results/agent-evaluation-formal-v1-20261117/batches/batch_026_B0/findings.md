# batch_026_B0

Attempted **30/30** planned episodes; confirmed native successes **23**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 14 | 171,307 | 0 |
| direct | medium | 2 | 2 | 14 | 171,214 | 0 |
| direct | high | 2 | 2 | 15 | 182,484 | 0 |
| react | low | 2 | 1 | 19 | 235,131 | 0 |
| react | medium | 2 | 2 | 16 | 196,809 | 0 |
| react | high | 2 | 1 | 20 | 250,429 | 0 |
| cap | low | 2 | 1 | 2 | 22,107 | 0 |
| cap | medium | 2 | 1 | 2 | 22,222 | 0 |
| cap | high | 2 | 1 | 2 | 23,419 | 0 |
| codeact | low | 2 | 1 | 8 | 100,872 | 0 |
| codeact | medium | 2 | 2 | 7 | 81,917 | 0 |
| codeact | high | 2 | 2 | 8 | 104,411 | 0 |
| pyrua | low | 2 | 1 | 8 | 96,526 | 0 |
| pyrua | medium | 2 | 2 | 8 | 96,502 | 0 |
| pyrua | high | 2 | 2 | 8 | 97,336 | 0 |

## Accounting

- input_tokens: known subtotal 1,836,820; unknown records 0.
- cached_input_tokens: known subtotal 1,288,192; unknown records 0.
- output_tokens: known subtotal 15,866; unknown records 0.
- reasoning_output_tokens: known subtotal 3,648; unknown records 0.
- total_tokens: known subtotal 1,852,686; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 26 --out NEW_AUDIT.json
```
