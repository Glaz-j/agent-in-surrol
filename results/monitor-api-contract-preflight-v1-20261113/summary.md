# Native API transport: execution parity

The [frozen preflight](../../runs/monitor-api-contract-preflight-v1-20261113/manifest.json)
and [reconstruction audit](final-audit.json) cover **18 valid native executions,
zero model requests, 669 simulator steps and 198 public-state queries**.

Three historical PSM programs each execute a clean and a strong-perturbation
scene at seed 1470. Each scene uses the same compiled historical candidate and
fixed checking policy under the old transport, the isolated abbreviated-prompt
transport and the isolated native-documentation transport.

| Transport | Executions | Successful completions | Steps | Queries | Repair invocations | Intervention steps |
|---|---:|---:|---:|---:|---:|---:|
| Old | 6 | 6 | 223 | 66 | 1 | 4 |
| Abbreviated control | 6 | 6 | 223 | 66 | 1 | 4 |
| Native documentation | 6 | 6 | 223 | 66 | 1 | 4 |

The audit reconstructs compilation, immutable budget claims and settlements,
physical conditions, all action perturbations, public-query counts and native
source/intervention dispatch. Paired action arrays, final states, completion,
queries and intervention events agree exactly across the three transports.
The check includes an actual four-step recovery invocation in each transport.

This validates the execution change while model calls are disabled. It does not
test whether the documentation changes generated code, reduces API violations,
or improves unseen-task success. The candidate comes from a previously completed
study; these six scenes are implementation fixtures, not a new algorithm benchmark.
The [correction description](../../docs/monitor-online-api-contract-correction.md)
explains the separate request-level tests and the limits of the treatment.

Reconstruct this audit in the configured native environment, using a new output
path because published artifacts are immutable:

```sh
python scripts/run_monitor_api_contract_preflight.py \
  runs/monitor-api-contract-preflight-v1-20261113 audit \
  --report /tmp/monitor-api-contract-preflight-audit.json
```
