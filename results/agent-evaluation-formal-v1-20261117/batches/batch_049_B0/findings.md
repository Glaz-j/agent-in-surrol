# batch_049_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 6 | 64,959 | 0 |
| direct | medium | 2 | 2 | 6 | 64,962 | 0 |
| direct | high | 2 | 2 | 6 | 64,971 | 0 |
| react | low | 2 | 2 | 9 | 99,163 | 0 |
| react | medium | 2 | 2 | 9 | 99,167 | 0 |
| react | high | 2 | 2 | 9 | 99,212 | 0 |
| cap | low | 2 | 2 | 2 | 20,624 | 0 |
| cap | medium | 2 | 2 | 2 | 20,662 | 0 |
| cap | high | 2 | 2 | 2 | 20,697 | 0 |
| codeact | low | 2 | 2 | 4 | 41,660 | 0 |
| codeact | medium | 2 | 2 | 4 | 41,775 | 0 |
| codeact | high | 2 | 2 | 4 | 42,049 | 0 |
| pyrua | low | 2 | 2 | 5 | 53,122 | 0 |
| pyrua | medium | 2 | 2 | 5 | 53,120 | 0 |
| pyrua | high | 2 | 2 | 5 | 53,167 | 0 |

## Accounting

- input_tokens: known subtotal 833,777; unknown records 0.
- cached_input_tokens: known subtotal 464,768; unknown records 0.
- output_tokens: known subtotal 5,533; unknown records 0.
- reasoning_output_tokens: known subtotal 393; unknown records 0.
- total_tokens: known subtotal 839,310; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 49 --out NEW_AUDIT.json
```
