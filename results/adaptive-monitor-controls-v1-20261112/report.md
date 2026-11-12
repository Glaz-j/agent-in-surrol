# Whole-program controls on the expanded monitoring bank

The [final audit](final-audit.json) verifies all **660 native executions**, with
zero invalid executions, 33,697 physical steps and 1,490 public-state queries.
This extension generates no new programs and makes no new model requests.

| Frozen method | Clean / 100 | Strong / 60 | Novel / 60 | Total / 220 | Steps | Queries |
|---|---:|---:|---:|---:|---:|---:|
| Direct complete-program repair | 94 | 41 | 23 | 158 | 11,218 | 470 |
| Text-guided complete-program repair | 98 | 41 | 23 | 162 | 11,230 | 460 |
| Code-retrieval complete-program repair | 98 | 41 | 23 | 162 | 11,249 | 560 |

Each arm covers all ten tasks × ten clean scenes and six manipulation tasks × ten
scenes in each disturbance condition. The 220-case denominator includes failures;
it must not be described as the original 100-scene normal benchmark.

The programs come from the previously audited whole-program study and are frozen
before this new bank. Their historical generation costs remain attributable:
direct 4 requests / 34,220 tokens, text guidance 4 / 44,916, and code retrieval
4 / 45,884. Those requests are not counted again as new attempts. Revalidating
the earlier 480 physical records and 12 model records executes no new physics.

The adaptive monitor study is still running. These results establish the complete
control side of the comparison; they do not establish a monitoring advantage.
The final comparison requires that study's independent full learning-chain audit
and paired initial-state checks. Text/code controls are limited adaptations,
not reproductions of complete ASPIRE, RoboRSI or PyRUA-REAL systems.
