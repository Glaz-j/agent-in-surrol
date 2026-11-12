# Adaptive physical counterexample acquisition

| Arm / stage | Pairs | Counterexamples | Missed | Harmful | Uncorrected | Unnecessary repair | Steps | Queries |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| shared initial | 6 | 1 | 1 | 0 | 0 | 0 | 484 | 94 |
| adaptive/search_only | 18 | 6 | 6 | 0 | 0 | 0 | 1530 | 280 |
| adaptive/confirmation | 6 | 3 | 3 | 0 | 0 | 0 | 496 | 96 |
| random/search_only | 18 | 5 | 5 | 0 | 0 | 0 | 1566 | 284 |
| random/confirmation | 6 | 4 | 4 | 0 | 0 | 0 | 530 | 98 |

| Arm | Selected development counterexamples | Retained on fresh seed | New fresh-seed counterexamples |
|---|---:|---:|---:|
| adaptive | 2 | 1 | 2 |
| random | 4 | 2 | 2 |

- Shared initial trials are charged once, separately from each arm's eighteen new paired search trials.
- Confirmation selects each arm's own development shortlist before the fresh seed; it is not a common population success-rate benchmark.
- Fresh-seed failures of previously successful cases are newly exposed counterexamples, not successful reproduction of development failures.
- A counterexample count is not a count of distinct failure mechanisms; similar perturbations may rediscover one failure.
- Only actual emitted monitor alarms establish detection. Unknown terminal alarm output is not silently labelled a miss.
- No new program or monitor was learned here; joint pair/layout/allocator evolution still requires its own experiment.
- Three exposed programs and one search/confirmation seed do not establish task-level generalization or statistical superiority.
