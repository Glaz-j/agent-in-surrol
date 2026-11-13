# V3 rejected-proposal compilation cross-check

All 12 static-validation rejections from the frozen continual V3 run were compiled with both the original and reachability-aware compilers against the parents available at their respective learning stages. Across 236 candidate/version/parent combinations, the original compiler accepted 134, and the corrected compiler accepted 224. All checked combinations passed for 11/12 proposals with the corrected compiler.

These are static compilation results, not robot trials. Passing this check does not establish successful manipulation or revalidate candidate ancestry and request-specific constraints. It does not change the frozen study, its rejected proposals, its selected checkpoints, or its costs.

| Learning checkpoint | Combinations | Original accepted | Corrected accepted | Remaining compiler errors |
| --- | ---: | ---: | ---: | --- |
| order0/joint/stage2 | 24 | 12 | 24 | None |
| order0/single/stage1 | 16 | 8 | 16 | None |
| order1/fixed/stage1 | 16 | 12 | 16 | None |
| order1/fixed/stage2 | 24 | 12 | 12 | native return value required |
| order1/joint/stage1 | 16 | 8 | 16 | None |
| order1/single/stage0 | 8 | 4 | 8 | None |
| order1/single/stage2 | 24 | 14 | 24 | None |
| order2/fixed/stage1 | 16 | 8 | 16 | None |
| order2/fixed/stage2 | 24 | 14 | 24 | None |
| order2/joint/stage1 | 20 | 16 | 20 | None |
| order2/joint/stage2 | 24 | 14 | 24 | None |
| order2/single/stage2 | 24 | 12 | 24 | None |

The 12 original rejected model requests consumed 259,568 recorded tokens and 12 HTTP attempts. The publication verifies their claim/receipt seals, request and response hashes, raw provider usage, and recorded request costs. These costs are already part of V3 learning costs and must not be added again. The separate provider timeout is outside this 12-proposal compilation comparison.

The comparison itself made zero model requests and zero native robot executions. Cases that compile only after correction identify sensitivity to the compiler; they do not establish that an update would have passed development selection or independent calibration. Remaining rejection messages are compiler observations, not a complete diagnosis of model versus infrastructure error.

The raw comparison, exact checker source archive, publication hash manifest, and original request/response records accompany this report. Final continual performance requires the separate full-study audit and evaluation.
