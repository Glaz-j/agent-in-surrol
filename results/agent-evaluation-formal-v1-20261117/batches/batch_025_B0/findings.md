# batch_025_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 5 | 55,467 | 0 |
| direct | medium | 2 | 2 | 5 | 55,473 | 0 |
| direct | high | 2 | 2 | 6 | 66,855 | 0 |
| react | low | 2 | 2 | 8 | 90,058 | 0 |
| react | medium | 2 | 2 | 8 | 90,058 | 0 |
| react | high | 2 | 2 | 8 | 90,132 | 0 |
| cap | low | 2 | 2 | 2 | 21,363 | 0 |
| cap | medium | 2 | 2 | 2 | 21,391 | 0 |
| cap | high | 2 | 2 | 2 | 21,502 | 0 |
| codeact | low | 2 | 2 | 4 | 44,533 | 0 |
| codeact | medium | 2 | 2 | 4 | 43,549 | 0 |
| codeact | high | 2 | 2 | 4 | 43,405 | 0 |
| pyrua | low | 2 | 2 | 4 | 43,899 | 0 |
| pyrua | medium | 2 | 2 | 5 | 55,339 | 0 |
| pyrua | high | 2 | 2 | 6 | 67,003 | 0 |

## Accounting

- input_tokens: known subtotal 804,257; unknown records 0.
- cached_input_tokens: known subtotal 413,184; unknown records 0.
- output_tokens: known subtotal 5,770; unknown records 0.
- reasoning_output_tokens: known subtotal 135; unknown records 0.
- total_tokens: known subtotal 810,027; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 25 --out NEW_AUDIT.json
```
