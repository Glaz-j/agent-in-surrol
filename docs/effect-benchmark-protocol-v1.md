# Full normal benchmark of execution-effect recovery

Declared 2026-11-12 before the first new full-benchmark episode. The user
explicitly requested complete experiments after the small-source pilot did not
pass its advancement gate. That pilot result remains unchanged; the present
evaluation is not described as having passed that gate.

## Fixed matrix and scope

All ten SurRoL tasks, scene seeds 1000–1009, and source-program groups 0, 1, 2.
The three new arms are `contact_slow`, `effect`, and `effect_fast`: 3 sources ×
10 tasks × 10 scenes × 3 arms = **900 new physical attempts**. Each source/arm
has exactly 100 cases. All results count, including unsuccessful execution.

The algorithm remains the previously published `repro/effect_recovery/control.py`.
The full-benchmark package adds an explicit applicability adapter: ECM tasks
have no gripper and retain their unchanged original programs and control.
The middleware's regrasp condition still requires a single-arm robot and an
explicit close followed by a lift. It does not add dual-arm handoff recovery.
The closed-motion cap control affects direct `move_to` calls with a negative
gripper command, including such calls in dual-arm programs; `move_to_both` is
not rewritten by this middleware. Those boundaries are reported, not hidden by
the aggregate score. Public query overhead is charged wherever monitoring runs.

Every task retains its original 50-step horizon, except ActiveTrack's 500-step
survival horizon. No reset, snapshot rollback, extra task horizon, new model
calls, generated patch, or online adaptation is introduced. The existing
bounded continuation and the previously declared one-regrasp/ten-extra-step cap
remain unchanged. Total task horizon still bounds both kinds of intervention.

This normal-scene matrix is **already exposed**, including through the earlier
baseline and the selected seed-1000 diagnostic. It extends full coverage of the
new method; it is not a new blind confirmation. Nine source-zero task/arm cases
overlap the earlier diagnostic settings and are deliberately executed again as
part of this single complete matrix. Earlier attempts are retained separately,
never replaced or selected according to which result is better.

## Baseline reuse and comparisons

The complete audited balanced normal report contains 1,500 offline attempts
across the five prior methods (`p0`, `speed`, `recover`, `fusion`, `simple`) and
one shared 100-attempt native-online reference. Reuse those exact records after
checking their hashes and initial conditions against the new runs. Do not pay
for rerunning an unchanged reference, count a native episode three times, or
pool the native online construction loop with fixed-program execution.

The complete union therefore contains **2,500 unique physical attempts**:
2,400 offline cases (eight methods, each with 100 cases per source) and 100
shared native-online cases. Only 900 are new in this campaign. Previous source
construction costs and native service faults retain their original accounting.

Report each source separately, with all ten per-task rows. The candidate is
`effect_fast`; the four planned paired references are `recover`, `fusion`,
`contact_slow`, and `effect`. Report gains and regressions on all 100 scenes,
two-sided exact discordance tests, and Holm adjustment over those four tests
within each source. Reuse the existing task-stratified paired bootstrap
(10,000 draws, seed 20261112) for descriptive 95% intervals. These are
post-exposure comparisons, not replacement confirmatory tests for the earlier
paper. Do not infer equivalence from nonsignificance.

Physical-efficiency comparisons use paired shared successes and report their
denominators. Show PSM motion separately from ECM's tracking horizons; also
retain all-attempt steps, path length, public queries, retries, effect probes,
missing-effect alarms, attempted regrasp steps and verified effects. A regrasp
attempt is not a successful recovery unless the measured outcome supports it.
Startup, execution and concurrent process occupancy are descriptive, not a
controlled wall-clock speedup. All failures remain in success and cost totals.

## Execution and integrity

Publish the complete manifest and code before dispatch. Four predetermined
lanes, fresh processes, 150-second outer watchdog, exclusive attempt folders,
original initial-state fingerprints, and full primitive/action traces.
Ordinary task failure is a measured outcome. Process, runtime or audit faults
are retained and stop dispatch rather than silently generating replacement
trials. Any necessary infrastructure amendment is separately recorded.

The audit checks source and runtime identities, transformed code, physical
action accounting, native terminal predicates (including full ActiveTrack
survival), effect records, query ledgers, zero new model use, and artifact
hashes. Reports may be generated at fresh checkpoint paths; a partial report
is never promoted to a final score. Published baseline identities and frozen
implementations are not edited. The final report binds the reporting code and
all audit inputs. New method adoption is a decision made from the complete
results, not an assumption built into the experiment.

The existing 36-scene manipulation disturbance panel remains a separate study.
No new all-task perturbation sweep is claimed or launched by this protocol.
