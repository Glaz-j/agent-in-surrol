# batch_048_B0

Attempted **30/30** planned episodes; confirmed native successes **29**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 15 | 174,713 | 0 |
| direct | medium | 2 | 2 | 15 | 174,724 | 0 |
| direct | high | 2 | 2 | 17 | 200,220 | 0 |
| react | low | 2 | 2 | 17 | 199,852 | 0 |
| react | medium | 2 | 2 | 17 | 199,936 | 0 |
| react | high | 2 | 2 | 18 | 213,486 | 0 |
| cap | low | 2 | 2 | 2 | 22,333 | 0 |
| cap | medium | 2 | 2 | 2 | 22,390 | 0 |
| cap | high | 2 | 2 | 2 | 23,128 | 0 |
| codeact | low | 2 | 2 | 6 | 68,946 | 0 |
| codeact | medium | 2 | 2 | 7 | 80,296 | 0 |
| codeact | high | 2 | 1 | 5 | 58,058 | 0 |
| pyrua | low | 2 | 2 | 8 | 93,298 | 0 |
| pyrua | medium | 2 | 2 | 8 | 93,398 | 0 |
| pyrua | high | 2 | 2 | 9 | 106,063 | 0 |

## Accounting

- input_tokens: known subtotal 1,717,972; unknown records 0.
- cached_input_tokens: known subtotal 1,197,184; unknown records 0.
- output_tokens: known subtotal 12,869; unknown records 0.
- reasoning_output_tokens: known subtotal 720; unknown records 0.
- total_tokens: known subtotal 1,730,841; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 48 --out NEW_AUDIT.json
```
