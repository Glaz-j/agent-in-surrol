# batch_032_B0

Attempted **30/30** planned episodes; confirmed native successes **26**; unknown native verdicts **0**; infrastructure failures **0**.

This is a batch-level evidence release, not the complete benchmark or a method ranking. All attempted cases remain included.

| Method | Effort | Attempts | Confirmed successes | Requests | Known total tokens | Unknown-use requests |
|---|---|---:|---:|---:|---:|---:|
| direct | low | 2 | 2 | 19 | 228,967 | 0 |
| direct | medium | 2 | 2 | 19 | 229,015 | 0 |
| direct | high | 2 | 2 | 20 | 242,017 | 0 |
| react | low | 2 | 2 | 22 | 269,316 | 0 |
| react | medium | 2 | 2 | 22 | 269,017 | 0 |
| react | high | 2 | 2 | 22 | 269,420 | 0 |
| cap | low | 2 | 1 | 2 | 23,080 | 0 |
| cap | medium | 2 | 1 | 2 | 23,149 | 0 |
| cap | high | 2 | 1 | 2 | 24,344 | 0 |
| codeact | low | 2 | 2 | 9 | 111,731 | 0 |
| codeact | medium | 2 | 1 | 7 | 85,666 | 0 |
| codeact | high | 2 | 2 | 9 | 112,656 | 0 |
| pyrua | low | 2 | 2 | 10 | 120,677 | 0 |
| pyrua | medium | 2 | 2 | 10 | 121,471 | 0 |
| pyrua | high | 2 | 2 | 12 | 147,524 | 0 |

## Accounting

- input_tokens: known subtotal 2,258,179; unknown records 0.
- cached_input_tokens: known subtotal 1,737,600; unknown records 0.
- output_tokens: known subtotal 19,871; unknown records 0.
- reasoning_output_tokens: known subtotal 3,878; unknown records 0.
- total_tokens: known subtotal 2,278,050; unknown records 0.

Cached input is included in input; reported reasoning is included in output. These buckets are not additive in that form. No billed price is asserted.

## Audit coverage

The audit checked request/response bytes and usage, all auxiliary roles, final native verdicts, original state/observation/trajectory fingerprints, initial images, same-scene context/runtime parity, physical action transforms and dispatcher accounting. Cross-batch pairing is checked by the aggregate audit.

The archive contains the root protocol and this batch's complete run directory, including terminal dispatch receipts, raw requests/responses, actions, images and failure records. Extract into a fresh directory and run:

```bash
python scripts/audit_agent_evaluation_campaign.py \
  --protocol EXTRACTED/protocol.json --run EXTRACTED \
  --batch-index 32 --out NEW_AUDIT.json
```
