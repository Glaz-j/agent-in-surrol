# Actual skill-body coverage under matched acquisition ceilings

| Acquisition | Paired samples | Samples with executed body | Single-group repairs / regressions | Learned completion | Native validation attempts |
|---|---:|---:|---:|---:|---:|
| temporal | 48 | 4 | 0 / 0 | 8/12 | 96 |
| guard_feasible | 36 | 28 | 2 / 0 | 10/12 | 84 |

| Execution | Successes | Physical steps | State queries |
|---|---:|---:|---:|
| original | 8/12 | 485 | 80 |
| temporal/learned | 8/12 | 485 | 136 |
| temporal/fixed/fixture_delivery_budget_v1 | 10/12 | 479 | 164 |
| temporal/fixed/grasp_phase_budget_v1 | 8/12 | 485 | 160 |
| guard_feasible/learned | 10/12 | 479 | 153 |
| guard_feasible/fixed/fixture_delivery_budget_v1 | 10/12 | 479 | 164 |
| guard_feasible/fixed/grasp_phase_budget_v1 | 8/12 | 485 | 160 |

- Both acquisition rules have the same two-probes-per-scene/version ceiling. Excluding structurally impossible sites may reduce consumed trials; report actual counts alongside the common ceiling.
- More applied bodies are a diagnostic result, not automatically better robot behavior. Completion, regressions and full execution costs are measured separately.
- The twelve cases were exposed development cases before this diagnostic. Repeated probes and two conditions share scene clusters; do not count them as independent transfer trials.
- No new model calls occur in this diagnostic. The same historical Astra candidate and its earlier acquisition costs are shared; no cost-free generation claim.
- The original factorial remains unchanged. A revised continual protocol starts fresh libraries and does not import these candidate outcomes.
