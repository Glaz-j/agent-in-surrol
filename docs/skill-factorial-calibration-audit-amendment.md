# Receipt-backed calibration inventory amendment

The frozen V3 factorial auditor completed its reconstruction steps but returned
`audit_valid: false` at the terminal directory check, with
`unaccounted calibration artifact`. The [failed audit](../results/skill-group-factorial-v3-20261113/final-audit.json)
is retained. The subsequent [complete supplemental V3 audit](../results/skill-group-factorial-v3-20261113/calibration-closure-audit-001.json)
passed; its [analysis](../results/skill-group-factorial-v3-20261113/calibration-closure-analysis-001.md)
reports all eight arms, including the negative joint result.

The calibration directory stores both selection/model metadata and physical
episode outputs. The frozen audit reconstructs those episodes through `matrix()`
and `episode()`, checks their paid claims, native results and evidence hashes,
then checks every calibration JSON file against `self.auxiliary`. That last set
contains records reconstructed through `expect()`, but not the native episode
files or their adjacent job files. Thus the final directory check omits a class
of evidence already checked earlier in the same audit.

The [inventory diagnosis](../results/skill-group-factorial-v3-20261113/calibration-inventory-diagnosis-001.json)
reconciles all 1,951 calibration JSON files: seven selection/model records and
1,944 receipt-backed execution/job files from 108 episodes in nine matrices.
There are no unexplained files. Its [read-only checker](../results/skill-group-factorial-v3-20261113/calibration-inventory-diagnosis-001.py.txt)
records the input hashes. This directory-level diagnosis is separate from the
complete semantic reconstruction, which subsequently passed.

The independent [supplemental auditor](../scripts/report_skill_group_factorial_closure.py)
inherits the frozen auditor and retains all its original semantic checks. For
each reconstructed calibration episode, it additionally admits only:

- the job already in the reconstructed job set;
- its receipt and receipt-authenticated process/result JSON;
- JSON evidence named by the result, contained within that episode and matching
  its recorded hash.

Any remaining unexplained calibration JSON still fails the audit. Files are not
ignored merely because they occur inside an episode directory. The supplement
also checks the prior failed auditor's hash, retains the failed result, writes
to a new output path and records its own hash and every additionally accounted
file. It changes no program, model response, selection, outcome, ledger, frozen
source or original auditor. No model or simulator execution is requested.

Four [tests](../tests/test_skill_factorial_calibration_closure.py) pass in the
native environment: unrelated JSON remains unaccounted; changed authenticated
evidence is rejected; a correctly hashed path outside the episode is rejected;
and a changed paid-job link is rejected.

The V3 and [V4 full supplemental reconstructions](../results/skill-group-factorial-v4-20261113/calibration-closure-audit-001.json)
passed. V4 reconstructs 3,264 native attempts and additionally accounts for
the receipt-authenticated calibration JSON from 252 episodes. Its
[final analysis](../results/skill-group-factorial-v4-20261113/calibration-closure-analysis-001.md)
still finds no joint routing benefit. V5's supplemental reconstruction is now
complete: the [V5 supplemental audit](../results/skill-group-factorial-v5-20261113/calibration-closure-audit-001.json)
reconstructs 3,536 native attempts, including 252 calibration episodes, and
eight valid model proposals. Its [analysis](../results/skill-group-factorial-v5-20261113/calibration-closure-analysis-001.md)
finds no joint benefit after the reachability and request-contract revisions.
Both versions' original inventory-failure reports remain unchanged.
The factorial supplement requires a preserved matching failure and an
explicitly selected version.

```sh
python scripts/report_skill_group_factorial_closure.py \
  runs/skill-group-factorial-v3-20261113 --version 3 \
  --prior-audit results/skill-group-factorial-v3-20261113/final-audit.json \
  --out /tmp/skill-factorial-v3-supplemental-audit.json
```

This amendment addresses evidence accounting. It provides no new algorithmic
contribution or task-performance improvement.

## Continual study extension, November 15

The continual V3 auditor returned the same inventory failure. The V4 study
finished, but its original audit process stopped without a final report. These
are distinct states: no completed V4 audit failure is invented or substituted.

The [continual supplement](../scripts/report_skill_group_continual_closure.py)
inherits the original auditor's complete `run()` implementation. After each
calibration episode passes the inherited `episode()` reconstruction, it admits
the reconstructed job and receipt-authenticated files through the same helper.
The original terminal directory predicate still rejects unexplained files.
The supplement records its own and the helper's hashes, all admitted files,
and the prior failed audit where one exists. V4 explicitly records that no
completed prior audit was supplied. The [V3 complete reconstruction](../results/skill-group-continual-v3-20261113/calibration-closure-audit-001.json)
has now passed, covering 5,840 native attempts and 27 model requests. Its
[analysis](../results/skill-group-continual-v3-20261113/calibration-closure-analysis-001.md)
and [checkpoint rejection explanation](../results/skill-group-continual-v3-20261113/rejection-explanation-001.md)
show no accepted skill update. The [V4 complete reconstruction](../results/skill-group-continual-v4-20261113/calibration-closure-audit-001.json)
has also passed: 6,822 native attempts, 27 model requests, 27 checkpoints and
32 reconstructed calibration episodes. Its [final analysis](../results/skill-group-continual-v4-20261113/calibration-closure-analysis-002.md)
and [rejection explanation](../results/skill-group-continual-v4-20261113/rejection-explanation-001.md)
show no accepted update. The original finalizer selected a generic analyzer
that does not support V4; the [dispatch amendment](../results/skill-group-continual-v4-20261113/analysis-dispatch-amendment-001.md)
preserves that traceback and binds the successful V4-specific analysis to the
same complete audit. No model or simulator execution was repeated.

The two test files pass 13 tests in the native environment, including inherited
receipt integrity tests and checks that unverified episodes, unreconstructed
episodes/jobs, foreign paths and unexplained JSON cannot bypass the inventory.
