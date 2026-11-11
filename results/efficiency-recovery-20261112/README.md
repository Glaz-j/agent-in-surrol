# Efficiency and recovery: development evidence

**Current status:** all ten first-round mechanism screens are complete. The
240-case cross-source gate and 90-case autonomous-helper comparison are audited;
the 1,584-case independent confirmation was frozen and published before launch.
Its [second checkpoint](confirmation-main-checkpoint02-audit.json) validates 191
episodes with no audit errors. Subsequently, the original dispatcher stopped at
310 terminal attempts after two upstream provider errors; [checkpoint 03](confirmation-main-checkpoint03-audit.json)
retains 308 validated episodes and both unresolved faults. Separate published
offline and online continuations have resumed unopened cases; live inference is
working again. See the [outage and continuation record](../../docs/confirmation-provider-outage-20261112.md).
The remaining matrix is running, and this is not a final method ranking.
[Read-only failure descriptions](confirmation-main-checkpoint02-failures.json)
preserve the four failures present in that checkpoint, without changing the
frozen algorithm.

See the [current research summary](../../docs/efficiency-recovery-progress-20261112.md)
and [generated manuscript components](../../paper/campaign/README.md). The notes
below preserve the chronological development record; their earlier “running”
and “not selected” statements describe those earlier snapshots.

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

## Parameter-only screen

All 72 numerical-candidate executions pass the independent artifact audit.
Each factor has 36 task/seed/condition cases; all use zero model calls.

| Step-displacement factor | Success | Common-success pairs | Step reduction | Tip path change |
|---|---:|---:|---:|---:|
| P0 | 33/36 | 33 | reference | reference |
| 1.15 | 33/36 | 33 | 7.60% | +0.26% |
| 1.30 | 36/36 | 33 | 13.06% | +0.15% |

The 1.30 factor fixes the same PegTransfer seed-1 failure in all three conditions.
These are correlated conditions of one base scene, not three independent seeds.
Native displacement caps remain enforced. Changes in action count do not imply
the same change in end-to-end time or path length. These results set a strong
simple baseline for more complex optimization and recovery algorithms.

Evidence: [candidate audit](parameters-audit.json),
[paired comparison](parameters-paired.json),
[raw screen](../../runs/efficiency-parameters-screen-v1-20261112/manifest.json).

## Runtime gates and first online pilot

All nine task/block combinations pass exact low-level action and tip-trajectory
parity against P0 when intervention is disabled. Four known PegTransfer seed-1
smoke cases succeed in 48 steps with one local continuation and no model calls;
P0 fails in 49 steps. This validates execution plumbing on exposed cases.

The 12-episode online pilot also passes artifact/usage auditing. Each method has
only three cases (one seed and attenuation condition per task), with a two-call
maximum per episode:

| Runtime mode | Success | Model calls, summed | Local continuations, summed |
|---|---:|---:|---:|
| Online from initial state | 3/3 | 6 | 0 |
| Flag-triggered model takeover | 3/3 | 2 | 0 |
| Progress-triggered local continuation/model takeover | 3/3 | 0 | 1 |
| Fixed two-motion takeover milestone | 1/3 | 6 | 0 |

The last row is an early-takeover ablation, **not** a completed periodic inference
scheduler. Its failures under a two-call cap do not establish a general advantage
over fixed-frequency planning. The progress method and local continuation are
hand-designed rules. This tiny pilot does not establish generalization or a
statistically reliable method advantage.

Evidence: [parity audit](adaptive-parity-audit.json),
[continuation smoke audit](adaptive-retry-smoke-audit.json),
[online pilot audit](adaptive-online-pilot-audit.json),
[runtime protocol](../../docs/adaptive-runtime-protocol-v1.md).

## Completed offline runtime screen

All 72 episodes pass independent auditing, including exact action/trajectory
parity of all 24 fixed-program executions with the calibration bank. Each row
below has twelve paired cases: three tasks, two development seeds and two
conditions (clean and temporary attenuation). All model-call counts are zero.

| Monitor / intervention | Short blocks: success / retries | Adaptive blocks: success / retries |
|---|---:|---:|
| Fixed program | 10/12 / 0 | 10/12 / 0 |
| Flag-triggered continuation | 11/12 / 7 | 11/12 / 3 |
| Progress-triggered continuation | 12/12 / 6 | 12/12 / 2 |

The PegTransfer seed-1 attenuation trace illustrates the mechanism. At step 13,
the initial approach reports unfinished movement but has reduced its target
distance by 88.2%. The flag method spends two steps finishing this approach.
Later, the carrying motion ends at step 46, leaving insufficient budget for its
three-step continuation while reserving two steps. The progress method proceeds
past the approach, reaches that carrying checkpoint at step 44, and can afford
the three-step continuation. The respective outcomes are failure and success.
This explains one observed development case, not a generally optimal rule.

Evidence: [full offline audit](adaptive-offline-screen-audit.json),
[flag decisions](../../runs/adaptive-offline-screen-v1-20261112/PegTransfer_s1_attenuation_retry_flags_adaptive_b0/arbitration/decisions.jsonl),
[progress decisions](../../runs/adaptive-offline-screen-v1-20261112/PegTransfer_s1_attenuation_retry_progress_adaptive_b0/arbitration/decisions.jsonl).

## Generation cost and stronger stress bank

All 24 four-arm synthesis attempts returned valid candidates and pass the
[final generation audit](generation-final-audit.json). The provider reports
372,344 input tokens, 78,778 output tokens, 451,122 total tokens and 167,808 cached
input tokens. Cache tokens are a subset of input tokens, not an additional cost.
The corresponding 288 execution evaluations are running; static validity alone
does not establish successful or efficient robot control.

The eight-slot feedback experiment ended with seven valid candidates and one
HTTP failure. The seven known-usage attempts total 122,110 tokens; the failed
attempt's usage is unknown. All 84 execution evaluations are complete and audited.
Every valid candidate succeeds in 12/12 cases, versus P0's 9/12. Across the nine
common successes, uniform and contrast feedback both use 331 steps in both
replicates. Outcome-aware feedback uses 322 and 331; tail's one available
replicate uses 322. Thus contrast adds no success or step advantage in this
pilot. Tail's failed generation slot is not replaced, so it has only one usable
replicate. See the
[feedback generation audit](feedback-generation-checkpoint02.json).
Execution evidence: [84-case audit](feedback-screen-audit.json),
[paired motion comparison](feedback-paired.json).

The separate stronger-stress calibration is complete and audited:

| Condition | P0 | Native expert |
|---|---:|---:|
| Initial geometry +6 mm x | 5/6 | 6/6 |
| Translation gain 0.5, steps 6-17 | 4/6 | 6/6 |
| Translation gain 0.25, steps 6-11 | 3/6 | 6/6 |
| Total | **12/18** | **18/18** |

These conditions introduce new failures beyond the mild v1 bank without changing
the native 50-step horizons. They remain known development scenes. Evidence:
[stress calibration audit](stress-calibration-audit.json),
[first parity gate](stress-parity-audit.json),
[remaining parity gate](stress-parity-rest-audit.json),
[seed-2 clean reference](stress-clean-reference-audit.json),
[factorial protocol](../../docs/stress-factorial-protocol-v1.md).
The 96-episode factorial intervention screen is running against 24 reused P0
references, comparing speed, flag retry, progress retry and speed+progress retry.

No winning method has been selected.
All cases are development; independent confirmation and all-ten-task evaluation
remain outstanding.

The first feedback-tail generation returned a completed HTTP 408 error body:
the upstream stream disconnected before completion. Its one attempt remains in
the record with unknown usage and no candidate; it is not replaced or charged
as zero tokens. Subsequent requests resumed only after a separate live generation
confirmed the provider was serving successful responses again.

## Local diagnostic result

All six failed P0 stress scenes enter a four-variant verified-prefix diagnostic,
with exact baseline replay and matching physical checkpoint hashes across fresh
resets. No intervention succeeds in 0/6; two continuation steps in 1/6; four
continuation steps or faster two-step continuation in 4/6 each. Both dual-arm
failures remain unresolved. All 1,107 environment steps include 692 replayed
prefix steps; no snapshot speedup is claimed.

Evidence: [24-case diagnostic audit](counterfactual-stress-audit.json),
[clean plumbing audit](counterfactual-smoke-audit.json),
[recovery protocol](../../docs/local-recovery-protocol-v1.md).
Twelve generated-helper requests have been frozen and started, covering two
task-indexed library replicates and six checkpoint-conditioned controls.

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
