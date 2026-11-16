# batch_003_B0

Attempted **30/30** planned episodes; confirmed native successes **30**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 5 | 53,889 | 0 |
| direct | medium | 2 | 2 | 6 | 64,899 | 0 |
| direct | high | 2 | 2 | 7 | 76,059 | 0 |
| react | low | 2 | 2 | 9 | 99,106 | 0 |
| react | medium | 2 | 2 | 8 | 87,820 | 0 |
| react | high | 2 | 2 | 10 | 110,527 | 0 |
| cap | low | 2 | 2 | 2 | 20,801 | 0 |
| cap | medium | 2 | 2 | 2 | 20,938 | 0 |
| cap | high | 2 | 2 | 2 | 21,124 | 0 |
| codeact | low | 2 | 2 | 4 | 41,793 | 0 |
| codeact | medium | 2 | 2 | 4 | 41,680 | 0 |
| codeact | high | 2 | 2 | 4 | 42,892 | 0 |
| pyrua | low | 2 | 2 | 5 | 53,064 | 0 |
| pyrua | medium | 2 | 2 | 5 | 53,058 | 0 |
| pyrua | high | 2 | 2 | 6 | 64,078 | 0 |

## Accounting

- input_tokens: known subtotal 845,226; unknown records 0.
- cached_input_tokens: known subtotal 484,224; unknown records 0.
- output_tokens: known subtotal 6,502; unknown records 0.
- reasoning_output_tokens: known subtotal 564; unknown records 0.
- total_tokens: known subtotal 851,728; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 3 --out NEW_AUDIT.json
```
