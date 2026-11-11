# Efficiency and recovery: development calibration

The first common evaluation bank is complete: **72/72 audited executions**,
36 paired scenes, zero model calls during calibration. These results characterize
the fixed original program and native expert; they are not a new-method result.

| Task | Fixed P0 | Native expert | Conditions |
|---|---:|---:|---|
| NeedlePick | 12/12 | 12/12 | clean, +2 mm geometry shift, temporary translation attenuation |
| PegTransfer | 9/12 | 12/12 | same |
| BiPegTransfer | 12/12 | 12/12 | same |
| Total | **33/36** | **36/36** | four known development seeds per task |

All three P0 failures are PegTransfer seed 1, one in each condition. No scenes
were excluded. Official expert success on every paired case establishes a
feasibility reference for this bank, not a universal task ceiling.

The perturbations are intentionally mild calibration conditions. They do not
create an additional failed P0 scene beyond the known failure. Recovery research
will need a separately frozen, calibrated stress bank rather than claiming
robustness from this already-easy set alone.

## Motion and diagnostic findings

* In clean NeedlePick scenes, P0 consumes 31.5 environment steps on average,
  versus 39.5 for the expert, while its mean tool path is longer: 0.14357 m
  versus 0.10496 m. Action count and path length must be reported separately.
* Clean BiPegTransfer averages 36.25 P0 steps versus 41.25 expert steps.
* Temporary attenuation increases P0 mean steps from 31.5 to 35.25 for
  NeedlePick and from 36.25 to 37.5 for BiPegTransfer, while preserving success.
* Six successful P0 runs contain a **nonterminal** `move_to.reached=False`:
  PegTransfer seeds 2/3 and all four BiPegTransfer seeds under attenuation.
  These observations motivate evaluating progress-aware intervention against a
  simple flag trigger. They do not prove that a particular monitor works.
* Three additional `reached=False` outcomes occur when NeedlePick seed 3 has
  already met the task success predicate. Every trigger baseline must check
  terminal success first; using these as avoidable alarms would be a weak control.

## Evidence and ongoing work

* [Independent calibration audit](calibration/audit.json): initial pairing,
  exact artifact hashes, action schedule, reconstructed tip path, final outcome,
  offline accounting and process completion.
* [Native parity audit](parity-audit.json): three source-seed P0 episodes match
  historical initial states, full primitive commands/results, step counts and
  backend success. Historical low-level action sequences were not archived;
  the parity claim is at the primitive-command/result boundary.
* [Raw calibration](../../runs/efficiency-calibration-v1-20261112/manifest.json).
* [Model-route catalog preflight](proxy-preflight.json): successful local
  proxy GET and reported Astra availability, not an inference result.
* [Full ten-mechanism protocol](../../docs/efficiency-recovery-protocol-v1.md).

The first optimization screen is running: four synthesis arms, two generations
per task (24 model requests), and six parameter-only candidates. Valid synthesis
candidates will have 288 evaluations if all generations pass; the numerical
baseline has 72. No winning method has been selected. All cases are development;
independent confirmation and all-ten-task evaluation remain outstanding.

Run within the documented compatible Python environment, from the repository:

```bash
python -m unittest tests.test_efficiency_scenarios tests.test_efficiency_audit \
  tests.test_efficiency_parameters tests.test_efficiency_generation_audit
python scripts/report_efficiency_suite.py runs/efficiency-calibration-v1-20261112 \
  --out /tmp/efficiency-calibration-reaudit.json
python scripts/efficiency_candidates.py --out runs/efficiency-generation-v1-20261112 --run
python scripts/evaluate_efficiency_candidates.py \
  --parameters runs/efficiency-parameters-v1-20261112 \
  --out runs/efficiency-parameters-screen-v1-20261112 --run
```

Generation requires the existing local proxy/token setup. Requests and attempts
are immutable; inspect an interrupted process before resuming. The native
runtime and old evidence files were not changed. Timing includes instrumentation;
the outer process wall time additionally includes validation and dependency
hashing. No monetary cost is inferred from the proxy configuration.
