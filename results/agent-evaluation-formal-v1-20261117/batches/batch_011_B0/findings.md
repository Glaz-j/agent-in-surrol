# batch_011_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 10 | 115,451 | 0 |
| direct | medium | 2 | 2 | 10 | 115,431 | 0 |
| direct | high | 2 | 2 | 11 | 126,703 | 0 |
| react | low | 2 | 2 | 13 | 150,969 | 0 |
| react | medium | 2 | 2 | 14 | 164,360 | 0 |
| react | high | 2 | 2 | 13 | 151,172 | 0 |
| cap | low | 2 | 2 | 2 | 21,530 | 0 |
| cap | medium | 2 | 2 | 2 | 21,651 | 0 |
| cap | high | 2 | 2 | 2 | 22,030 | 0 |
| codeact | low | 2 | 2 | 5 | 55,476 | 0 |
| codeact | medium | 2 | 2 | 6 | 67,993 | 0 |
| codeact | high | 2 | 2 | 4 | 44,473 | 0 |
| pyrua | low | 2 | 2 | 6 | 68,228 | 0 |
| pyrua | medium | 2 | 2 | 6 | 68,235 | 0 |
| pyrua | high | 2 | 2 | 6 | 68,929 | 0 |

## Accounting

- input_tokens: known subtotal 1,253,949; unknown records 0.
- cached_input_tokens: known subtotal 788,736; unknown records 0.
- output_tokens: known subtotal 8,682; unknown records 0.
- reasoning_output_tokens: known subtotal 455; unknown records 0.
- total_tokens: known subtotal 1,262,631; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 11 --out NEW_AUDIT.json
```
