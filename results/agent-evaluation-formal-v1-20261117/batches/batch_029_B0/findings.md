# batch_029_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 4 | 43,828 | 0 |
| direct | medium | 2 | 2 | 4 | 43,833 | 0 |
| direct | high | 2 | 2 | 6 | 66,415 | 0 |
| react | low | 2 | 2 | 8 | 89,510 | 0 |
| react | medium | 2 | 2 | 8 | 89,689 | 0 |
| react | high | 2 | 2 | 8 | 89,774 | 0 |
| cap | low | 2 | 2 | 2 | 21,021 | 0 |
| cap | medium | 2 | 2 | 2 | 21,025 | 0 |
| cap | high | 2 | 2 | 2 | 21,084 | 0 |
| codeact | low | 2 | 2 | 4 | 42,357 | 0 |
| codeact | medium | 2 | 2 | 4 | 42,742 | 0 |
| codeact | high | 2 | 2 | 4 | 42,993 | 0 |
| pyrua | low | 2 | 2 | 4 | 43,195 | 0 |
| pyrua | medium | 2 | 2 | 4 | 43,355 | 0 |
| pyrua | high | 2 | 2 | 5 | 54,606 | 0 |

## Accounting

- input_tokens: known subtotal 751,485; unknown records 0.
- cached_input_tokens: known subtotal 378,752; unknown records 0.
- output_tokens: known subtotal 3,942; unknown records 0.
- reasoning_output_tokens: known subtotal 150; unknown records 0.
- total_tokens: known subtotal 755,427; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 29 --out NEW_AUDIT.json
```
