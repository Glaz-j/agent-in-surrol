# All-task and repeated-source development gate

This extends the screened execution mechanisms to all ten native tasks and the
three source cohorts, without reopening or altering the earlier runtime packages.
The source cohorts are the original pilot seed-zero programs and the complete
native seed-one and seed-two programs. All sources retain their entire assistant
sequence, including non-code replies and finish messages. Speed adjustment edits
only direct `robo.move_to` / `robo.move_to_both` calls in Python, using the already
screened 1.30 multiplier and native physical cap. It does not replace arbitrary
programs with a shorter candidate representation. Existing parameters, waypoint
logic, source code dependencies and successful/failed source outcomes are retained.

The six PSM tasks use the reviewed public-state monitor and bounded continuation.
The four ECM tasks retain their native frozen program: their camera/roll/tracking
API has no grasp or gripper predicates, so PSM-specific changes are explicitly
inapplicable. ECM outcomes and costs remain in the complete ten-task report.
ActiveTrack retains its 500-step survival horizon and separate tracking quality.
All nine goal tasks retain 50 steps. The host pins ActiveTrack trajectory RNG
before boot exactly as in the paired native protocol.

## Gates and declared development matrix

1. Replay all ten tasks at each program's own source seed: 30 native parity runs.
   Independently match native initial scene, observation, images and trajectory;
   entire native primitive-call ledger excluding timestamps/durations; success
   and environment steps. New instrumentation records every requested/applied
   physics action and trajectory length, including ECM's distinct action shape.
   This gate validates measurement and source replay, not optimization quality.
2. On historical development seed 3, run all ten tasks and all three sources with
   five arms: unchanged P0, speed, recovery, speed plus recovery, and speed plus
   simple-flag recovery. This is 150 episodes, including ECM unchanged controls.
3. Extend the two additional sources on the same three reviewed manipulation
   tasks, development seed 3, and position6/long-attenuation/strong-attenuation:
   2 sources x 3 tasks x 3 conditions x 5 arms = 90 episodes. The clean cases are
   already in step 2 and are not silently rerun. Physical perturbations are not
   generalized to unreviewed fixture or camera tasks.

Together these 240 development comparisons test transfer across generated
programs and native tasks before independent confirmation. All methods retain
each declared scenario, including algorithm failures. Each source cohort is
reported separately. Frozen ECM controls must not be described as improvements
caused by PSM-specific mechanisms.

The runtime also exposes a two-call hybrid, simple-flag hybrid, periodic and
flag-triggered replanning controls, plus a four-call native online reference.
These are available for the subsequent declared budget comparison; availability
does not mean these extra arms are already evaluated. The local-first controller
is a hand-designed budget rule. Neither learned optimal resource allocation nor
formal correctness of Python preconditions is claimed.

## Independent confirmation remains unopened

The historical seed audit conservatively treats 0-99 as development-exposed.
It found no run evidence for 1000-1099 within its stated search boundary. Before
using that region, refresh the exposure record, freeze the selected algorithm,
all controls, task/scene matrix and analysis rules, then publish their identities.
No independent performance claim follows from these development gates.

## Gate outcome and launch

All 30 native parity runs are complete and independently audited. Initial
conditions, native primitive ledgers, physical step counts and backend outcomes
match in every case. All three ActiveTrack runs retain 500 steps. Four focused
unit tests cover preservation of non-code responses, bounded PSM speed edits,
unchanged ECM behavior, simple-flag local continuation and native ECM online
state access (the first test covers both response and speed checks).

The partial second audit initially rejected ActiveTrack because it compared the
backend survival verdict directly with the public goal-success bit. The source
backend explicitly defines ActiveTrack survival as truncation without loss.
The corrected audit checks that rule and the full 500-step horizon, retaining
the failed checker report; no simulation was rerun to change that outcome.

With the complete gate frozen, the declared 240-case matrix ran through
`scripts/run_deployment_development.py`, with two independent simulator workers.
Shared-machine process times are retained, but this concurrent screen is not a
controlled latency benchmark. Final speed claims require matched physical-step
analysis and a separate timing experiment if wall-clock gains are asserted.

## Complete development outcome

All 240 episodes pass their artifact audits, and the paired aggregation verifies
all five arms share initial scene, observations, images, trajectory, intervention
and source identity within each case. The complete report is
`results/efficiency-recovery-20261112/deployment-development-paired-final.json`.

| Source / setting | P0 | Speed | Recovery | Speed + recovery | Speed + simple flags |
|---|---:|---:|---:|---:|---:|
| Source 0 / all ten normal tasks | 10/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| Source 1 / all ten normal tasks | 9/10 | 10/10 | 10/10 | 10/10 | 10/10 |
| Source 2 / all ten normal tasks | 9/10 | 10/10 | 9/10 | 10/10 | 10/10 |
| Source 1 / manipulation stress | 5/9 | 7/9 | 9/9 | 9/9 | 9/9 |
| Source 2 / manipulation stress | 8/9 | 7/9 | 9/9 | 9/9 | 9/9 |

Speed alone regresses on one source-two stress scene that P0 completes; recovery
removes that failure in the combined arms. Across the sixteen normal PSM cases
where all arms succeed, P0 takes 473 physical steps and speed/fusion/simple take
407 (13.95% fewer). ECM retains native behavior, including ActiveTrack's 500
steps, and is reported separately rather than included in this PSM percentage.

Both recovery and fusion complete all eighteen stress cases. Recovery uses 723
steps and fusion 629 (13.00% fewer); the simple-flag combination uses 630.
Fusion uses ten local continuations versus thirteen for simple flags, but has no
additional success. These are small exposed-scene differences. Monitoring also
increases public-state queries relative to fixed execution; the full report
retains that overhead. Neither independent generalization nor controlled wall
latency is established by this screen.
