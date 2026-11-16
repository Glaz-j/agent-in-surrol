# batch_014_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 4 | 43,690 | 0 |
| direct | medium | 2 | 2 | 4 | 43,690 | 0 |
| direct | high | 2 | 2 | 5 | 54,929 | 0 |
| react | low | 2 | 2 | 6 | 66,418 | 0 |
| react | medium | 2 | 2 | 8 | 89,240 | 0 |
| react | high | 2 | 2 | 8 | 89,384 | 0 |
| cap | low | 2 | 2 | 2 | 20,883 | 0 |
| cap | medium | 2 | 2 | 2 | 20,813 | 0 |
| cap | high | 2 | 2 | 2 | 20,850 | 0 |
| codeact | low | 2 | 2 | 4 | 42,650 | 0 |
| codeact | medium | 2 | 2 | 4 | 42,168 | 0 |
| codeact | high | 2 | 2 | 4 | 43,038 | 0 |
| pyrua | low | 2 | 2 | 4 | 42,935 | 0 |
| pyrua | medium | 2 | 2 | 4 | 42,938 | 0 |
| pyrua | high | 2 | 2 | 4 | 43,254 | 0 |

## Accounting

- input_tokens: known subtotal 702,796; unknown records 0.
- cached_input_tokens: known subtotal 324,096; unknown records 0.
- output_tokens: known subtotal 4,084; unknown records 0.
- reasoning_output_tokens: known subtotal 352; unknown records 0.
- total_tokens: known subtotal 706,880; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 14 --out NEW_AUDIT.json
```
