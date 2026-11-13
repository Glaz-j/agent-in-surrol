# V3: complete learning-stage reconstruction

The [third learning audit](learning-prefix-audit-003.json) passes for all **27 learning checkpoints**, including **1,360 native executions and 27 model requests**. It reconstructs proposal validation, development selection, the retained version registry, independent calibration and the sealed evaluation plans. **No update was accepted: all 27 checkpoints retain the original program.** This result describes the frozen V3 implementation; it does not establish that continual skill learning is ineffective in general.

Twenty-four stages selected no eligible development improvement. Three selected a development candidate but rejected it during independent calibration: success counts matched the incumbent, while the predeclared resource cost increased.

| Stage | Incumbent / proposed successes | Incumbent cost | Proposed cost | Old / new regressions |
|---|---:|---:|---:|---:|
| order0/fixed/stage1 | 7/8 / 7/8 | 1.420 | 1.740 | 0 / 0 |
| order0/fixed/stage2 | 11/12 / 11/12 | 2.505 | 3.230 | 0 / 0 |
| order0/single/stage2 | 11/12 / 11/12 | 2.505 | 3.435 | 0 / 0 |

Costs in this table are the protocol's resource units, not currency. Keeping the incumbent therefore follows the frozen acceptance rule; unchanged plans do not demonstrate successful skill acquisition or prevention of negative transfer by a learned library.

The 27 requests comprise **14 valid proposals, 12 rejected proposals and one provider timeout**. Their recorded token total is **540,305**, with token usage unknown for the timeout (`model_call-0016`, order1/single/stage1). Failed requests retain their paid slots and known costs. These learning costs are cumulative and overlap earlier prefix publications; do not add prefix totals together.

Compiler restrictions materially limit interpretation. The [all-rejection static comparison](all-rejections-static-crosscheck-001.md) found that all checked candidate/version/parent combinations pass the reachability-aware compiler for 11 of the 12 rejected proposals. The remaining proposal encounters the documented [final-return format restriction](remaining-return-contract-001.md). Static acceptance after a correction does not establish that those proposals would pass development or calibration. Frozen V3 records are unchanged; the separate V4 study evaluates the corrected compiler with fresh libraries.

The execution snapshot underlying this audit contains 1,370 native attempts: the 1,360 learning attempts plus ten already-settled evaluation attempts captured when the audit started. All 1,370 were valid native executions. Those extra attempts do not establish completion of any 160-case checkpoint evaluation. The full continual evaluation comprises 28 paired matrices and remains pending, so this publication makes no final performance or continual-benefit claim.

The [machine-readable summary](complete-learning-summary-003.json) binds all 27 checkpoint records and the sealed evaluation plan to the passing audit. Its [exporter archive](complete-learning-summary-003.py.txt) checks stage agreement, source hashes and calibration decisions. The publication includes the raw artifacts covered by the audit snapshot and learning reconstruction.

The exporter uses the preserved [earlier descriptive extraction](complete-learning-source-extraction-003.json) as input. To reproduce the export in a separate checkout, copy that file to `_internal/continual-v3-learning-summary-001.json` and the exporter archive to `_internal/export_continual_v3_learning003.py`; its outputs are exclusive and must be absent in that reproduction checkout. The historical extraction's pending-audit wording records its original scope; the passing audit and the bound summary above supersede that status.
