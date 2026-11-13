# Receipt-backed calibration inventory amendment

The frozen V3 factorial auditor completed its reconstruction steps but returned
`audit_valid: false` at the terminal directory check, with
`unaccounted calibration artifact`. The [failed audit](../results/skill-group-factorial-v3-20261113/final-audit.json)
is retained. This note does not establish a passing complete factorial audit.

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
complete semantic reconstruction still running below.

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

The V3 full supplemental reconstruction is running separately. Its result must
pass before the factorial outcomes are described as fully audited. V4 and V5
have the same final inventory check; their active audits are left intact. The
supplement can be used only after a preserved matching failure, with the
corresponding version explicitly selected.

```sh
python scripts/report_skill_group_factorial_closure.py \
  runs/skill-group-factorial-v3-20261113 --version 3 \
  --prior-audit results/skill-group-factorial-v3-20261113/final-audit.json \
  --out /tmp/skill-factorial-v3-supplemental-audit.json
```

This amendment addresses evidence accounting. It provides no new algorithmic
contribution or task-performance improvement.
