# Exact recovery-body and applicability pilot

This is the first paid native test of the two unmodified Astra bodies from
`recovery-joint-initial-proposals-v1-20261115`. It is a pilot of body-specific
effect learning and cross-program deployment. It is not a complete iterative
generation/learning loop, an independent model-search repetition, or the final
ten-task by ten-scene benchmark. Further feedback-guided proposals and matched
unguided generation remain necessary to test the complete research hypothesis.

## Frozen split and behavior

Use source programs 0, 1 and 2 from the existing adaptive-monitor study on three
new initial scene seeds 1730, 1731 and 1732, each under the mixed disturbance:
nine development episodes per body. Calibration uses those same three source
programs on seed 1733 with clean and strong conditions: six episodes per candidate.
Screening uses source programs 3 through 12 and seeds 1734 through 1736: 30 clean,
18 strong and 18 novel cases. Programs and initial scenes are disjoint between
development/calibration and screening. NeedleReach, GauzeRetrieve and
NeedleRegrasp are additionally absent from the three training task families.
The four ECM tasks use the disclosed original-program fallback. Root manifests
are inventoried for explicit seed collisions; prior task/source exposure remains.

Base action modifications, checkpoint layout, source continuation and the native
50-step horizon remain fixed to the historical `actions_simple` candidate.
The native maximum of two repair invocations per episode also remains unchanged;
a later positive monitor decision need not invoke another physical repair.
The four bodies are simple continuation, the historical recovery, and both
unmodified Astra proposals. No proposal is silently edited or dropped after
seeing its outcomes. All four use the same compiler and native execution API.

## Body-specific training and selection

For each body, compile an unconditional `True` training monitor, run all nine
unmonitored controls, then intervene once at each reachable eligible checkpoint
with positive remaining budget. Include successful controls and low-budget sites.
Each intervention gets a fresh state query and runs the complete unmonitored
source suffix. Verify initial state, checkpoint and exact physical-prefix parity.
Labels use the existing full-episode success/resource utility and bind the exact
body hash. Do not reuse historical old-monitor-gated labels as unconditional
training evidence. Every control and probe is paid and retained.

Fit the common cluster-balanced effect tree with depth three, minimum two scene
clusters per eligible positive leaf, margin zero and the existing empirical
support margins. Any invalid or excluded planned training outcome prevents
fitting that body; it does not produce a selectively filtered training set.
These choices provide no population-level safety guarantee.

The fixed-library portfolio contains both fixed bodies; the joint portfolio
contains all four. Both use the same state-dependent highest-positive-supported
effect selector, breaking ties by identifier. Missing any required fitted model
causes the corresponding whole portfolio to fall back to `actions_simple`, with
the missing bodies and invalid-training disposition explicitly recorded. Such
a fallback cannot count as successful learned-method evidence.

Calibration evaluates original code, all four bodies under each of three fixed
monitors (`True`, simple, historical), and the two learned portfolios. Select the
fixed-monitor comparator from all twelve body/guard combinations using eligible
execution, most successes, fewest regressions against original, highest utility,
then identifier. Thus this comparator may retain a fixed body if the new code
is worse. Invalid original calibration or no eligible candidate selects the
disclosed `actions_simple` fallback. The learned portfolios are evaluated as
fitted, without selecting away poor calibration results.

Freeze all six screening specifications before any screening rollout: original,
actions_simple, historical_full, fixed_library_learned, generated_fixed, and
joint_learned. Report calibration and screening separately. The generated_fixed
arm is the calibration-selected single body/guard; fixed_library_learned and
joint_learned are state-dependent portfolios. This asymmetry is explicit, and
the latter pair isolates expanding the fixed library with generated behavior.

## Costs, failure handling and audit

The native ceiling is derived before execution from four bodies times nine
controls plus at most one probe per compiled cell, 90 calibration episodes,
and 396 screening episodes. The compiled helper header is included in the probe
ceiling conservatively. Actual attempts may be lower. Use two workers, a
180-second episode watchdog, no runtime model calls and no retries. An invalid
attempt remains charged. The initial generation cost (one request, 36,261
provider-reported tokens) stays attached as shared discovery cost; historical
base-program discovery is additional and is not claimed free.

The final auditor reconstructs exact body provenance, complete reachable probe
coverage, paired labels, fitting, unmonitored parity across bodies, calibration
selection, compiled applications, screening matrices, native runtime actions,
learned-trigger/predictor parity and all costs. It checks exact episode coverage
against the ledger, retaining invalid results. A valid audit with invalid trials
does not become a fully valid learned-method experiment.

Report normal/strong/novel outcomes separately, paired gains/regressions, withheld
task-family outcomes, positive training scene clusters, failed attempts, physical
steps, state queries and inherited model costs. Pilot success alone does not
establish superiority to equal-budget random program generation; that comparison
and further genuine joint updates remain required before advancing the algorithm.
