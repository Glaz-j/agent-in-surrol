# batch_040_B0

Attempted **30/30** planned episodes; confirmed native successes **28**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 25 | 313,527 | 0 |
| direct | medium | 2 | 2 | 25 | 313,684 | 0 |
| direct | high | 2 | 2 | 27 | 344,203 | 0 |
| react | low | 2 | 2 | 28 | 357,262 | 0 |
| react | medium | 2 | 2 | 28 | 357,213 | 0 |
| react | high | 2 | 2 | 29 | 371,343 | 0 |
| cap | low | 2 | 2 | 2 | 22,837 | 0 |
| cap | medium | 2 | 2 | 2 | 23,219 | 0 |
| cap | high | 2 | 1 | 2 | 24,445 | 0 |
| codeact | low | 2 | 2 | 10 | 125,619 | 0 |
| codeact | medium | 2 | 2 | 9 | 109,408 | 0 |
| codeact | high | 2 | 1 | 8 | 101,583 | 0 |
| pyrua | low | 2 | 2 | 11 | 134,731 | 0 |
| pyrua | medium | 2 | 2 | 10 | 122,634 | 0 |
| pyrua | high | 2 | 2 | 13 | 164,685 | 0 |

## Accounting

- input_tokens: known subtotal 2,865,114; unknown records 0.
- cached_input_tokens: known subtotal 2,227,712; unknown records 0.
- output_tokens: known subtotal 21,279; unknown records 0.
- reasoning_output_tokens: known subtotal 2,266; unknown records 0.
- total_tokens: known subtotal 2,886,393; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 40 --out NEW_AUDIT.json
```
