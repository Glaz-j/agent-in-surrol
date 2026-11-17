# batch_042_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 18 | 226,926 | 0 |
| direct | medium | 2 | 2 | 19 | 241,807 | 0 |
| direct | high | 2 | 2 | 20 | 257,966 | 0 |
| react | low | 2 | 2 | 21 | 268,751 | 0 |
| react | medium | 2 | 2 | 22 | 280,134 | 0 |
| react | high | 2 | 2 | 23 | 295,624 | 0 |
| cap | low | 2 | 2 | 2 | 21,982 | 0 |
| cap | medium | 2 | 2 | 2 | 22,259 | 0 |
| cap | high | 2 | 2 | 2 | 23,383 | 0 |
| codeact | low | 2 | 2 | 7 | 84,732 | 0 |
| codeact | medium | 2 | 2 | 8 | 104,469 | 0 |
| codeact | high | 2 | 2 | 10 | 142,823 | 0 |
| pyrua | low | 2 | 2 | 9 | 110,298 | 0 |
| pyrua | medium | 2 | 2 | 11 | 139,114 | 0 |
| pyrua | high | 2 | 2 | 10 | 126,400 | 0 |

## Accounting

- input_tokens: known subtotal 2,329,965; unknown records 0.
- cached_input_tokens: known subtotal 1,728,896; unknown records 0.
- output_tokens: known subtotal 16,703; unknown records 0.
- reasoning_output_tokens: known subtotal 2,277; unknown records 0.
- total_tokens: known subtotal 2,346,668; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 42 --out NEW_AUDIT.json
```
