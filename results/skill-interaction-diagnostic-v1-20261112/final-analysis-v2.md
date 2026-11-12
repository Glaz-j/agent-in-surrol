# Conditional skill interaction diagnostic

Audited 198 physical executions, 0 new model calls, 8320 steps and 3031 queries.

| Structure | Scene split | Cases | Reached interaction cells | Positive / zero / negative utility interaction | Joint-only success | Joint fails, any single succeeds | Redundant single successes |
|---|---|---:|---:|---:|---:|---:|---:|
| atomic_actuation_repair | exposed_selection | 6 | 12/12 | 0 / 12 / 0 | 0 | 0 | 0 |
| atomic_actuation_repair | fresh | 12 | 24/24 | 0 / 20 / 4 | 0 | 0 | 2 |
| bounded_acquisition_release_barriers | exposed_selection | 6 | 8/8 | 0 / 8 / 0 | 0 | 0 | 0 |
| bounded_acquisition_release_barriers | fresh | 12 | 16/16 | 0 / 8 / 8 | 0 | 1 | 0 |

- Interaction cells share scenes and controls; they are not independent trials for significance tests.
- A positive utility interaction can arise from cost/path changes without repairing a failure. Binary outcomes are reported separately.
- Negative interaction can reflect two individually sufficient repairs hitting the binary success ceiling, or genuine composition harm. Both categories are counted separately.
- A joint-only success means baseline and both single modifications fail while their combination succeeds, with both planned assignments reached.
- All assignments are diagnostic instruments selected from baseline traces, not a deployable learned choice policy.
- Seed 1215 was already exposed in selection; only 1220/1221 are fresh in this diagnostic. No aggregation hides that distinction.
- Results are conditional on three training programs and the fixed generated versions, not evidence of continual task transfer.
