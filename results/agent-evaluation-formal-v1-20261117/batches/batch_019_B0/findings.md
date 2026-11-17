# batch_019_B0

Attempted **30/30** planned episodes; confirmed native successes **26**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 24 | 298,437 | 0 |
| direct | medium | 2 | 2 | 24 | 298,425 | 0 |
| direct | high | 2 | 2 | 27 | 341,939 | 0 |
| react | low | 2 | 2 | 27 | 340,960 | 0 |
| react | medium | 2 | 2 | 27 | 340,852 | 0 |
| react | high | 2 | 2 | 29 | 370,457 | 0 |
| cap | low | 2 | 2 | 2 | 22,784 | 0 |
| cap | medium | 2 | 2 | 2 | 23,161 | 0 |
| cap | high | 2 | 2 | 2 | 24,610 | 0 |
| codeact | low | 2 | 1 | 8 | 105,526 | 0 |
| codeact | medium | 2 | 1 | 9 | 113,770 | 0 |
| codeact | high | 2 | 0 | 9 | 120,028 | 0 |
| pyrua | low | 2 | 2 | 10 | 123,180 | 0 |
| pyrua | medium | 2 | 2 | 12 | 150,698 | 0 |
| pyrua | high | 2 | 2 | 14 | 176,817 | 0 |

## Accounting

- input_tokens: known subtotal 2,829,767; unknown records 0.
- cached_input_tokens: known subtotal 2,172,032; unknown records 0.
- output_tokens: known subtotal 21,877; unknown records 0.
- reasoning_output_tokens: known subtotal 2,282; unknown records 0.
- total_tokens: known subtotal 2,851,644; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 19 --out NEW_AUDIT.json
```
