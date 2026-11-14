# Where the observed joint-versus-random gap occurs

The completed main study gives joint **180/220** and random search **210/220**.
Both deploy fixed runtime policies after calibration. Their execution programs,
monitors, checkpoint layouts and repair bodies differ, so this comparison does
not isolate a single causal factor.

The [binding record](mechanism-binding-001.json) checks 2,387 recorded inputs
and implementation files and cross-checks success, steps and queries against
the [complete final analysis](final-analysis.md). The diagnostic JSON was
created before the complete audit and retains its original audit-pending flag;
the binding records the now-completed audit without rewriting those originals.
No additional simulator or model calls were made for these analyses.

## Recovery calls versus physical action

The [all-case trace analysis](monitor-joint-random-all-cases-mechanism-001.json)
covers all 220 paired cases, including 40 original-code camera fallbacks.

| Measure | Joint | Random search |
|---|---:|---:|
| Completed tasks | 180/220 | 210/220 |
| Total physical steps | 11,067 | 11,073 |
| State queries | 1,662 | 1,778 |
| Repair invocations | 34 | 48 |
| Repair invocations with positive physical-step count | 0 | 39 |
| Physical steps during repairs | 0 | 112 |

In all 30 cases where joint fails and random search succeeds, both arms invoke
a repair, but only random search advances physical actions during that repair.
Across these cases random repair contributes 83 steps. Joint's other four
repair invocations also contribute zero physical steps. A monitor alarm and a
repair function call therefore do not establish that an effective recovery
action occurred. The trace comparison does not establish that one particular
guard explains all zero-step calls, nor that repair-body changes alone explain
the success difference.

## Why the learned joint allocator was not deployed

The [calibration reconstruction](monitor-calibration-fallback-001.json) exactly
reproduces the frozen selection decision. On nine development cases, the
learned allocator completes nine versus five for fixed checks. On the separate
18-case calibration bank, all three learned thresholds complete 17 versus 12
for fixed checks. Each learned threshold nevertheless has one episode with
unknown monitor-risk evidence, so all three fail the predeclared eligibility
rule and deployment falls back to fixed checks.

The [step-bound check](monitor-calibration-step-bound-001.json) traces these
three calibration exceptions to generated `max_step` values of 0.10, 0.25 and
0.20 world units, exceeding the native 0.05 limit. The same calibration case is
involved at all three thresholds. These are caught execution exceptions within
the repair flow; the audit separately determines native episode validity.

The [request-contract check](monitor-online-api-contract-001.json) verifies
that all three requests use the frozen abbreviated system prompt, which omits
the numeric bound. Their public context still includes the world scale and a
legal source-code example. Thus the evidence establishes an omitted explicit
contract, not complete absence of usable information or sole causation by the
prompt. The later [matched API-documentation pilot](../monitor-api-contract-pilot-v1-20261113/summary.md)
tests that engineering change on 12 familiar-family cases; it does not replace
this frozen experiment or validate a corrected full joint algorithm.

## Interpretation

The complete result supports neither an extra joint-learning gain nor a
successful learned-allocation deployment for the selected joint candidate.
Two concrete failure points are visible: calibration rejects learned policies
after generated API violations, and the deployed fixed joint repairs consume
no physical steps. A further experiment would have to separate these factors
with prospective controls before attributing the gap to one mechanism.

The archived checker sources are provided as `.py.txt` files alongside the
JSON. Their original `_internal/` locations and hashes are retained in the
binding map; restore those relative locations when replaying the historical
checkers. The main raw execution publication remains separately tracked in
the [research status](../../docs/program-learning-results-20261115.md).
