# batch_013_B0

Attempted **30/30** planned episodes; confirmed native successes **26**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 1 | 13 | 154,572 | 0 |
| direct | medium | 2 | 2 | 14 | 167,893 | 0 |
| direct | high | 2 | 2 | 15 | 179,700 | 0 |
| react | low | 2 | 2 | 18 | 218,267 | 0 |
| react | medium | 2 | 2 | 18 | 218,253 | 0 |
| react | high | 2 | 2 | 18 | 218,687 | 0 |
| cap | low | 2 | 1 | 2 | 22,374 | 0 |
| cap | medium | 2 | 1 | 2 | 22,227 | 0 |
| cap | high | 2 | 1 | 2 | 23,359 | 0 |
| codeact | low | 2 | 2 | 8 | 98,924 | 0 |
| codeact | medium | 2 | 2 | 7 | 81,860 | 0 |
| codeact | high | 2 | 2 | 8 | 101,670 | 0 |
| pyrua | low | 2 | 2 | 9 | 106,540 | 0 |
| pyrua | medium | 2 | 2 | 9 | 106,634 | 0 |
| pyrua | high | 2 | 2 | 9 | 107,437 | 0 |

## Accounting

- input_tokens: known subtotal 1,811,894; unknown records 0.
- cached_input_tokens: known subtotal 1,314,816; unknown records 0.
- output_tokens: known subtotal 16,503; unknown records 0.
- reasoning_output_tokens: known subtotal 3,720; unknown records 0.
- total_tokens: known subtotal 1,828,397; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 13 --out NEW_AUDIT.json
```
