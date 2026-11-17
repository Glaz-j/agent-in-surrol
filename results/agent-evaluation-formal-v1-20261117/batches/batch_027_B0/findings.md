# batch_027_B0

Attempted **30/30** planned episodes; confirmed native successes **28**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 23 | 288,725 | 0 |
| direct | medium | 2 | 2 | 23 | 286,254 | 0 |
| direct | high | 2 | 2 | 26 | 329,395 | 0 |
| react | low | 2 | 2 | 26 | 330,423 | 0 |
| react | medium | 2 | 2 | 26 | 331,204 | 0 |
| react | high | 2 | 2 | 28 | 360,310 | 0 |
| cap | low | 2 | 1 | 2 | 22,746 | 0 |
| cap | medium | 2 | 1 | 2 | 22,993 | 0 |
| cap | high | 2 | 2 | 2 | 24,136 | 0 |
| codeact | low | 2 | 2 | 9 | 112,334 | 0 |
| codeact | medium | 2 | 2 | 8 | 96,980 | 0 |
| codeact | high | 2 | 2 | 8 | 107,383 | 0 |
| pyrua | low | 2 | 2 | 11 | 134,940 | 0 |
| pyrua | medium | 2 | 2 | 12 | 150,305 | 0 |
| pyrua | high | 2 | 2 | 14 | 179,614 | 0 |

## Accounting

- input_tokens: known subtotal 2,757,361; unknown records 0.
- cached_input_tokens: known subtotal 2,048,640; unknown records 0.
- output_tokens: known subtotal 20,381; unknown records 0.
- reasoning_output_tokens: known subtotal 1,987; unknown records 0.
- total_tokens: known subtotal 2,777,742; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 27 --out NEW_AUDIT.json
```
