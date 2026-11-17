# batch_039_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 5 | 54,356 | 0 |
| direct | medium | 2 | 2 | 5 | 54,362 | 0 |
| direct | high | 2 | 2 | 6 | 65,585 | 0 |
| react | low | 2 | 2 | 8 | 88,706 | 0 |
| react | medium | 2 | 2 | 8 | 88,706 | 0 |
| react | high | 2 | 2 | 8 | 88,646 | 0 |
| cap | low | 2 | 2 | 2 | 20,527 | 0 |
| cap | medium | 2 | 2 | 2 | 20,617 | 0 |
| cap | high | 2 | 2 | 2 | 20,619 | 0 |
| codeact | low | 2 | 2 | 4 | 41,764 | 0 |
| codeact | medium | 2 | 2 | 4 | 41,857 | 0 |
| codeact | high | 2 | 2 | 4 | 42,315 | 0 |
| pyrua | low | 2 | 2 | 4 | 42,760 | 0 |
| pyrua | medium | 2 | 2 | 4 | 42,603 | 0 |
| pyrua | high | 2 | 2 | 4 | 42,754 | 0 |

## Accounting

- input_tokens: known subtotal 752,277; unknown records 0.
- cached_input_tokens: known subtotal 404,736; unknown records 0.
- output_tokens: known subtotal 3,900; unknown records 0.
- reasoning_output_tokens: known subtotal 240; unknown records 0.
- total_tokens: known subtotal 756,177; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 39 --out NEW_AUDIT.json
```
