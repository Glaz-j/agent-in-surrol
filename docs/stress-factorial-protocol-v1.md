# Stronger stress calibration and first factorial combination

The v1 2 mm / short 0.5-gain perturbations produced no additional P0 failures.
Before selecting a final recovery method, freeze a separate stress bank with
the same native 50-step horizons, exact-state APIs and success predicates:

* `position6`: translate the intact manipulation fixture/object geometry and
  goal +6 mm in world x at step zero. Preserve body orientation and velocity,
  regenerate expert waypoints for both policies, and refresh the observation.
* `attenuation_long`: apply translation gain 0.5 at steps 6 through 17 inclusive.
* `attenuation_strong`: apply translation gain 0.25 at steps 6 through 11 inclusive.
* `clean`: retain unchanged native execution as the common reference.

Rotation and jaw actions are unchanged. The action schedule is indexed by
environment step, independent of policy, phase and observed outcome. Expert
waypoints are never exposed to tested programs. All failures remain in reported
denominators; an expert failure is diagnostic and does not establish impossibility.

First run clean parity gates for all six policies on seed 1 of three tasks.
P0/expert must exactly reproduce calibration actions, speed must reproduce the
1.30 parameter candidate, and both retry rules must reproduce the completed
offline runtime screen. Speed-plus-progress has no prior counterpart; check its
candidate ancestry, unchanged scenario and explicit retry ledger instead.

Then calibrate all three stress conditions on NeedlePick, PegTransfer and
BiPegTransfer, seeds 1 and 2, with P0 and the native expert: 36 episodes. These
are already exposed base seeds, never an independent confirmation set. Inspect
calibration for feasibility and implementation errors; do not silently discard
hard cases or change a condition after seeing candidate outcomes.

The first factorial screen compares P0, speed only (A), progress-triggered
continuation only (B), and A+B on the same three stress conditions and clean
reference. Add the flag-triggered continuation as a strong simple comparator.
The speed factor 1.30 was selected on the earlier development bank; the monitor
and retry helper are unchanged from the first runtime implementation. All
policies use adaptive blocks and zero model calls. This isolates motion tuning
and recovery, not the still-incomplete model-call arbitration algorithm.

Calibration has passed all 36 artifact audits: P0 succeeds in 12/18 stress cases
and the native expert in 18/18. By condition, P0 is 5/6 for position6, 4/6 for
long attenuation and 3/6 for strong attenuation. All 18 clean gate episodes also
passed, including 15 exact reference comparisons and three new fusion checks.
Three additional seed-2 clean P0 references passed exact action parity.

The factorial run executes 96 new episodes (four intervention policies on
24 scenes). Reuse 24 already completed P0 references: 18 stress calibration
episodes, the three seed-1 clean parity episodes and three seed-2 clean reference
episodes. This avoids rerunning unchanged controls. The paired comparator
requires matching evaluator, source, scenario and initial-state hashes across
these roots; count each reused reference once in the total experiment cost.

Report success by task/condition; fix/regression pairs and action/path changes on
common successes; extra state queries, local interventions and full execution
time. Costs of prior parameter selection and development still count. A+B is
not presumed superior: the first PegTransfer clean plumbing case uses 39 steps
with A+B versus 38 with A alone, despite both succeeding.

The isolated `repro/stress` package leaves the archived v1 executor unchanged.
It reuses its action transformation/recorder and the frozen runtime monitor,
and records hashes of all three packages. Each episode has a 150-second outer
watchdog; partial attempts are not restarted blindly. The independent auditor
checks complete artifacts, actual action schedules on both arms, path metrics,
initial-state pairing, candidate identity and zero-inference accounting.

Entry points: `python -m repro.stress.suite` and
`python scripts/report_stress_suite.py <root> --out <new-audit-file>`.
Use `--parity` for clean gates against the existing v1 evidence banks.
