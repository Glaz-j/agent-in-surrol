# Completed fixed recovery failure distribution

All 184 native attempts completed and passed the sealed audit. The 192 planned
slots include eight explicitly unsupported xy-controller applications. There
were no invalid executions, unknown-cost attempts, model calls or automatic
retries. Total execution cost: 7,602 physical steps and 2,143 state queries.

| Controller | Success / planned | Clean | Fault 14 | Fault 22 | Fault 30 |
|---|---:|---:|---:|---:|---:|
| Original | 16/48 | 7/12 | 5/12 | 2/12 | 2/12 |
| Direct endpoint | 26/48 | 12/12 | 8/12 | 4/12 | 2/12 |
| Direct fixed regrasp | 35/48 | 12/12 | 9/12 | 8/12 | 6/12 |
| xy + fixed regrasp | 33/48 | 10/12 | 9/12 | 8/12 | 6/12 |

The xy row includes two unsupported slots in every condition. On common support
(40 cases), direct regrasp and xy + regrasp both succeed on the same 33 cases.
The hindsight union of all three fixed controllers also succeeds on 33: there
is no completion headroom from choosing among these whole controllers in this
screen. This does not rule out new recovery bodies or within-episode composition.
On their 33 jointly successful cases, direct regrasp costs 1,300 steps / 364
queries versus 1,300 / 541 for xy + regrasp (32.7% fewer queries). This is a
fixed-control comparison, not a learned-method result or action-trace equality.

Direct regrasp adds 19 successes over the original with no success regressions.
Of its 13 failed cases, four gain attachment during repair but still fail the
whole task; nine fail without measured attachment gain during repair. All 13
reach the 50-step limit. This motivates controlled tests of physical recovery
and continuation budget; it does not by itself identify the cause of failure.
Seven failures have all fixed controls supported; the other six have xy
unsupported and must not be described as failures of all three controls.

All six task/scene clusters have matching initial scene and observation hashes
across their program sources and controller conditions. These are six physical
scene clusters, not 48 independent scenes. Fault windows with no command change
have no clean/fault action or final-state mismatch. Outcomes and ineffective
faults remain in the denominators. These development results are not the earlier
100-episode standard benchmark or a held-out generalization claim.

Evidence: [sealed full audit](final-audit.json), [paired failure catalogue](failure-catalogue.json),
[complete normalized feedback](complete-feedback.json). The feedback contains
all 48 cases / 192 slots, including unsupported dispositions; exact sharing
packs 4,646,314 case bytes into 1,032,308 bytes. The full model payload is
1,042,183 bytes. No model request has been made with it; token/context fit has
not been established. Host-only provenance must not be submitted to the model.

Decision: retain direct fixed regrasp as the strong comparator. Do not expand
the rejected contact-refresh candidates or a selector over this fixed library.
Investigate new multi-step repair behavior and remaining-program feasibility
before launching a new learned-method transfer study. Reserved final scenes
remain unused by this screen.

## Follow-up: continuation costs

The [complete 48-case continuation analysis](continuation-costs.json) verifies
all source evidence and separates original calls from recovery calls. The four
attachment-gaining failures have only 6 / 6 / 23 / 20 steps left after that
repair, versus observed clean suffix costs of 13 / 13 / 32 / 32. These are
descriptive references, not causal minimum-time estimates. Two bimanual cases
also spend six repair steps with almost no net tip motion. See the
[interpretation and next interface check](../../docs/recovery-continuation-costs-v1.md).
No additional model or native execution was used.

## Follow-up: bounded model feedback

The [declared lossy projection](projected-feedback-v1.json) keeps all 48 cases,
192 slots, 184 valid physical trajectories and 1,571 physical intervals, with
exact 7,602-step / 2,143-query accounting. It adds the exact fixed-progress
wrapper and all 48 of that stronger comparator's outcome/cost rows (its detailed
traces are not projected). Lengths and angles use integer micro-units; every
retained field is checked against the complete source. Query snapshots and other
omissions are documented in the [projection contract](../../docs/recovery-feedback-projection-v1.md).

The concrete historical synthesis envelope is **121,256 bytes**, below the
existing 128,000-byte local request cap. Four integrity tests pass. This is a
local wire-size check, not a provider context-capacity claim or a transmitted
request. No new model or native execution was used; the next actual synthesis
must freeze its own contract and recheck the final payload.

## Original pre-execution freeze record

# Fixed recovery failure distribution: frozen 192-slot development screen

All **23 supported controller applications compile** across six original
programs. The remaining xy-plus-regrasp application retains the original
source-101 BiPegTransfer compilation rejection; the direct controllers support
that source. Three focused tests cover crossed scene scheduling, complementary
controller headroom, and exclusion of invalid/unsupported evidence.

| Controller | Planned cases | Native attempts | Unsupported |
|---|---:|---:|---:|
| Original PyRUA program | 48 | 48 | 0 |
| Direct endpoint recovery | 48 | 48 | 0 |
| Direct fixed regrasp | 48 | 48 | 0 |
| Fixed xy update + regrasp | 48 | 40 | 8 |
| Total | 192 | 184 | 8 |

Every source runs on both development seeds 52000 and 52001, with clean and
three-step jaw-open overrides beginning at steps 14, 22 and 30. This crosses
two program sources, three tasks, two scene seeds and four conditions. The
twelve program/scene pairs share six task/scene clusters; they are not twelve
independent physical scenes or search repetitions. Common support has 40 cases.

The goal is to identify failures beyond the strongest fixed controls and check
whether different fixed controllers have complementary success. New model
calls: **zero**. Keep normal failures, ineffective/late faults, invalid attempts,
all costs and the unsupported source in the complete denominators. No rejected
contact-refresh candidate is expanded, and no learned method is admitted.

The [protocol](../../docs/recovery-failure-distribution-v1.md) and
[manifest with all applications](../../runs/recovery-failure-distribution-v1-20261116/manifest.json)
are frozen before native execution. The required
[six-source direct-attachment audit](../recovery-direct-coverage-v1-20261116/final-audit.json)
passes. Preparation was performed in the pinned native WSL environment; a
Windows preparation check stopped at the platform implementation guard before
creating the run directory or executing any episode. No results are available
at this freeze. Completed execution will be audited before interpretation.

The [paired failure-catalogue analysis](../../docs/recovery-failure-catalogue-v1.md)
was added during the original-controller runs. It will separate actual command
changes, measured grasp losses, clean/fault outcome differences and physical
recovery followed by full-task completion. Its three focused tests pass; it
requires the complete primary audit before producing results and changes no
running experiment input.

A [complete-feedback builder](../../docs/recovery-distribution-feedback-v1.md)
is also ready for the finished audit. Its
[24-trajectory historical check](../recovery-distribution-feedback-preflight-v1-20261116/README.md)
retains all normalized motion/query evidence under exact state/trajectory
sharing. This adds no model request and makes no claim about the ongoing
screen's outcomes or the eventual request's context size.
