# Archived search30 treatment-exposure diagnostic

Only `archive-78ba27d-repair-v3-checkpoint30` was read. Frozen manifest `3b68cabe1553b8d984c25bab3154f2d345f1765425188bf9ec1b56eaa0cc45f5`; 30/30 closed search slots.

No selector was rerun and no final results were read. These are descriptive exposures, not evidence of causal benefit.

## Actual selected ranks (zero-based, fixed bank order)

| Task | Round | Method | Selected7 | Probes (sampling order) |
|---|---:|---|---|---|
| BiPegTransfer | 0 | B2 | [0, 1, 2, 3, 4, 5, 6] | [5, 6] |
| BiPegTransfer | 0 | B3 | [0, 1, 2, 3, 4, 5, 6] | [5, 6] |
| BiPegTransfer | 0 | B4 | [0, 1, 2, 3, 4, 5, 6] | [5, 6] |
| BiPegTransfer | 0 | C1 | [0, 1, 2, 3, 4, 16, 26] | [26, 16] |
| BiPegTransfer | 0 | A1 | [0, 1, 2, 3, 4, 8, 17] | [8, 17] |
| NeedleRegrasp | 0 | B3 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| NeedleRegrasp | 0 | B4 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| NeedleRegrasp | 0 | C1 | [0, 1, 2, 3, 15, 29, 32] | [29, 15, 32] |
| NeedleRegrasp | 0 | A1 | [0, 1, 2, 3, 4, 8, 38] | [8, 4, 38] |
| NeedleRegrasp | 0 | B2 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| PegTransfer | 0 | B4 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| PegTransfer | 0 | C1 | [0, 1, 2, 3, 12, 19, 25] | [25, 19, 12] |
| PegTransfer | 0 | A1 | [0, 1, 2, 3, 10, 17, 27] | [27, 17, 10] |
| PegTransfer | 0 | B2 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| PegTransfer | 0 | B3 | [0, 1, 2, 3, 4, 5, 6] | [4, 5, 6] |
| BiPegTransfer | 1 | B3 | [0, 1, 2, 3, 4, 7, 8] | [7, 8] |
| BiPegTransfer | 1 | B4 | [0, 1, 2, 3, 4, 7, 8] | [7, 8] |
| BiPegTransfer | 1 | C1 | [0, 1, 2, 3, 4, 25, 39] | [25, 39] |
| BiPegTransfer | 1 | A1 | [0, 1, 2, 3, 4, 8, 17] | [8, 17] |
| BiPegTransfer | 1 | B2 | [0, 1, 2, 3, 4, 7, 8] | [7, 8] |
| NeedleRegrasp | 1 | B4 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |
| NeedleRegrasp | 1 | C1 | [0, 1, 2, 3, 9, 13, 15] | [15, 13, 9] |
| NeedleRegrasp | 1 | A1 | [0, 1, 2, 3, 4, 8, 38] | [8, 4, 38] |
| NeedleRegrasp | 1 | B2 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |
| NeedleRegrasp | 1 | B3 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |
| PegTransfer | 1 | C1 | [0, 1, 2, 3, 16, 23, 25] | [16, 23, 25] |
| PegTransfer | 1 | A1 | [0, 1, 2, 3, 8, 10, 24] | [8, 24, 10] |
| PegTransfer | 1 | B2 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |
| PegTransfer | 1 | B3 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |
| PegTransfer | 1 | B4 | [0, 1, 2, 3, 7, 8, 9] | [7, 8, 9] |

All ten method pairs per task/round, exact IDs, intersections, unions and Jaccards are in JSON.

| Task | Round | Pair | Selected intersection | Probe intersection | Same incumbent |
|---|---:|---|---:|---:|---|
| BiPegTransfer | 0 | B3/B4 | 7/7 | 2 (2,2) | True |
| BiPegTransfer | 0 | B4/C1 | 5/7 | 0 (2,2) | True |
| BiPegTransfer | 0 | B4/A1 | 5/7 | 0 (2,2) | True |
| BiPegTransfer | 0 | C1/A1 | 5/7 | 0 (2,2) | True |
| BiPegTransfer | 1 | B3/B4 | 7/7 | 2 (2,2) | True |
| BiPegTransfer | 1 | B4/C1 | 5/7 | 0 (2,2) | True |
| BiPegTransfer | 1 | B4/A1 | 6/7 | 1 (2,2) | True |
| BiPegTransfer | 1 | C1/A1 | 5/7 | 0 (2,2) | True |
| NeedleRegrasp | 0 | B3/B4 | 7/7 | 3 (3,3) | True |
| NeedleRegrasp | 0 | B4/C1 | 4/7 | 0 (3,3) | True |
| NeedleRegrasp | 0 | B4/A1 | 5/7 | 1 (3,3) | True |
| NeedleRegrasp | 0 | C1/A1 | 4/7 | 0 (3,3) | True |
| NeedleRegrasp | 1 | B3/B4 | 7/7 | 3 (3,3) | True |
| NeedleRegrasp | 1 | B4/C1 | 5/7 | 1 (3,3) | True |
| NeedleRegrasp | 1 | B4/A1 | 5/7 | 1 (3,3) | True |
| NeedleRegrasp | 1 | C1/A1 | 4/7 | 0 (3,3) | True |
| PegTransfer | 0 | B3/B4 | 7/7 | 3 (3,3) | True |
| PegTransfer | 0 | B4/C1 | 4/7 | 0 (3,3) | True |
| PegTransfer | 0 | B4/A1 | 4/7 | 0 (3,3) | True |
| PegTransfer | 0 | C1/A1 | 4/7 | 0 (3,3) | True |
| PegTransfer | 1 | B3/B4 | 7/7 | 3 (3,3) | False |
| PegTransfer | 1 | B4/C1 | 4/7 | 0 (3,3) | False |
| PegTransfer | 1 | B4/A1 | 5/7 | 1 (3,3) | False |
| PegTransfer | 1 | C1/A1 | 4/7 | 0 (3,3) | False |

## A1 uncertainty and geometry

Signature denominators include only accepted, audited same-policy failures. A zero denominator is `null`, not zero uncertainty.

| Task | Round | Known history / 40 | Known failures | Unknown-arm signatures | Unlocated fallback | Selection reasons |
|---|---:|---:|---:|---|---|---|
| BiPegTransfer | 0 | 40/40 | 1 | 0/1 | 0/1 | {'public_feature_farthest': 2} |
| BiPegTransfer | 1 | 40/40 | 1 | 0/1 | 0/1 | {'public_feature_farthest': 2} |
| NeedleRegrasp | 0 | 40/40 | 0 | 0/0 | 0/0 | {'public_feature_farthest': 3} |
| NeedleRegrasp | 1 | 40/40 | 0 | 0/0 | 0/0 | {'public_feature_farthest': 3} |
| PegTransfer | 0 | 40/40 | 5 | 1/5 | 1/5 | {'uncovered_failure_signature': 2, 'public_feature_farthest': 1} |
| PegTransfer | 1 | 7/40 | 0 | 0/0 | 0/0 | {'public_feature_farthest': 3} |

- BiPegTransfer: 0/560 initial feature blocks missing; 0/40 cases have any missing block; 0/40 missing feature objects.

- NeedleRegrasp: 0/560 initial feature blocks missing; 0/40 cases have any missing block; 0/40 missing feature objects.

- PegTransfer: 0/280 initial feature blocks missing; 0/40 cases have any missing block; 0/40 missing feature objects.

## Actual B3/B4 model payload

Canonical JSON payload length is confirmed against the exact suffix of each raw request. B3 trace count zero is the intended summary-only treatment.

| Task | Round | Method | Payload characters | UTF8 bytes | Visible trace events | Removed by 4000-character limit |
|---|---:|---|---:|---:|---:|---:|
| BiPegTransfer | 0 | B3 | 1418 | 1418 | 0 | 0 |
| BiPegTransfer | 0 | B4 | 12079 | 12079 | 17 | 4 |
| BiPegTransfer | 1 | B3 | 1419 | 1419 | 0 | 0 |
| BiPegTransfer | 1 | B4 | 12084 | 12084 | 17 | 4 |
| NeedleRegrasp | 0 | B3 | 1382 | 1382 | 0 | 0 |
| NeedleRegrasp | 0 | B4 | 12633 | 12633 | 14 | 0 |
| NeedleRegrasp | 1 | B3 | 1383 | 1383 | 0 | 0 |
| NeedleRegrasp | 1 | B4 | 12647 | 12647 | 14 | 0 |
| PegTransfer | 0 | B3 | 1422 | 1422 | 0 | 0 |
| PegTransfer | 0 | B4 | 12415 | 12415 | 18 | 0 |
| PegTransfer | 1 | B3 | 1375 | 1375 | 0 | 0 |
| PegTransfer | 1 | B4 | 4704 | 4704 | 14 | 0 |

## Interpretation boundaries

- Descriptive treatment exposure, not causal attribution or a method comparison outcome.
- Selected7 are gate/probe subsets of the 40-case development bank, not full-bank evaluation.
- B2 selects gate cases but receives no feedback and always generates from P0; round1 gate parent can differ.
- Different round1 incumbents mean overlapping case IDs need not mean equal trajectories or feedback.
- Initial geometry remains frozen paid P0 public-state features, not new incumbent observations.
- Unknown arm / unlocated failure signature is separate from unknown verdict and unobserved bank cases.
- B3 intentionally has summary only; its host window metadata is not a trace delivered to the model.
- Characters and UTF8 bytes are not tokenizer counts; source-window truncation differs from character-limit removal.
- This checks recorded hashes/mappings and request suffixes; it does not replace the independent full artifact audit.

Definitions: archived `selection.py:142-182` (failure eligibility/signature), `selection.py:199-217` (recorded A1 reasons), `selection.py:272-329` (payload window and character cap), `feedback.py:398-407` (fallback signature), `feedback.py:503-541` (initial public geometry), `prompts.py:195-202` (request serialization). Source files and all read artifacts have byte hashes in JSON.
