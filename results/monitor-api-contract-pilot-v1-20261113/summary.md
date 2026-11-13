# Matched native API documentation pilot

The complete native API reference achieved **11/12** successful tasks, compared
with **7/12** for the abbreviated API prompt and **6/12** without intervention.
The [reconstruction audit](final-audit.json) passed for all 36 native executions
and 24 model requests. All 12 paired physical prefixes and request contexts match
apart from system documentation and native elapsed-time records.

| Arm | Success | Regressions vs control | Simulator steps | Public queries | Model requests | Tokens | Sum model wall seconds |
|---|---:|---:|---:|---:|---:|---:|---:|
| control | 6/12 | 0 | 504 | 80 | 0 | 0 | 0.00 |
| abbreviated | 7/12 | 2 | 532 | 101 | 12 | 48,658 | 317.28 |
| native | 11/12 | 0 | 508 | 99 | 12 | 93,939 | 262.77 |

The native-documentation arm uses 1.93 times as many tokens as the abbreviated
arm. Its measured model wall time is lower in this run; this is separate from
token consumption and is not a controlled latency advantage. Total incremental
cost is 1,544 simulator steps, 280 public queries and 142,597 tokens. There are
zero unknown token attempts and zero invalid native executions. Historical
candidate learning and source-generation costs are inherited inputs, not free
learning and not included in these incremental totals.

## Failure and rejection accounting

The abbreviated arm produced 12 valid proposals, but three executed repairs
raised motion step-bound exceptions: `p0-s1501-mixed`, `p1-s1501-mixed` and
`p2-s1501-mixed`. It also regressed on two scenes completed by the control.

The native arm produced 11 valid proposals and one rejected proposal. The
rejected proposal is **PegTransfer, seed 1500, mixed** (`p1-s1500-mixed`): it
reads undeclared source globals `g` and `high`, contrary to the local repair-body
contract. The frozen validator reproduces this rejection without executing the
body. The existing program then continues and completes the task, so this scene
is a task success with a paid rejected repair, not a successful generated repair.

The native arm's only task failure is **BiPegTransfer, seed 1501, mixed**
(`p2-s1501-mixed`). Its repair proposal passes validation and raises no recorded
repair exception, but the episode reaches its 50-step horizon without success.
This failure is distinct from the rejected PegTransfer proposal. The native arm
has no executed-repair exceptions and no regressions relative to the control.

## Interpretation and provenance

The [predeclared protocol](../../docs/monitor-online-api-contract-pilot-v1.md)
crosses three familiar PSM programs with two initial seeds and two perturbations.
All scenes remain in the denominator. It replaces the entire API section,
including ranges, units and return types; it does not isolate one bound sentence.
The historical joint candidate and selected checkpoints remain fixed. Both arms
use one Astra request per eligible scene with alternating treatment order.

This is evidence that the interface documentation materially affects this
pipeline's observed repair outcomes. Twelve scenes do not establish task-family
transfer, a learned allocation benefit, a general success-rate improvement, or
an A+B algorithm contribution. A separate frozen calibration and evaluation is
needed before making those claims.

The [machine summary](summary.json) binds the audit, raw results, rejected
response and exporter by SHA-256. [The exporter](summary.py.txt) performs only
read-only aggregation and static validation; it makes no model or robot calls.
The full [raw study](../../runs/monitor-api-contract-pilot-v1-20261113) retains
failed attempts and their costs.
