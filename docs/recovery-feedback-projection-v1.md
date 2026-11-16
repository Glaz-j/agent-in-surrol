# Complete-cohort evidence within the local request cap

The lossless normalized feedback from the 184-attempt distribution is 1,042,183
bytes before the request envelope. The existing proposer enforces 128,000 total
request bytes. This artifact prepares a declared lossy projection; it does not
change that cap, send a model request, or claim a provider context limit.

## Retained information

Keep all 48 cases, all 192 original-controller slots (184 valid executions and
eight unsupported slots), and all 1,571 physical primitive intervals in order.
Keep exact episode success, physical steps, paid-query counts, repair membership,
action caps and controller disposition. Simultaneous arms share one physical
step count. Unsupported or invalid slots cannot receive invented trajectories.

Physical boundaries retain arm count, arm identity, remaining budget, holding,
full tool Euler angles, object yaw, jaw opening, grasp-relative tip/place
vectors, geometric goal error, world scale and termination/truncation. Action
sides retain grasp-relative target, commanded jaw/closure, speed, tolerance,
relative target angle, outcome fields and within-call grasp displacement.

Shared tables encode repeated states, vectors, motions and trajectories. Length
and angle scalars use integer micrometres/microradians, with maximum rounding
error about half of those units. Column names describe **decoded** units. Divide
encoded length/angle values by 1,000,000; never scale indices, counts, step caps,
gripper values or world scale. Boolean fields use 0/1, with null for inapplicable
fields. Source Python remains byte-for-byte unchanged as string contents.

The stronger fixed-progress comparator is additionally represented by its exact
wrapper source and **all 48 outcome/cost rows**. Its detailed physical traces
are not included in this projection. This summary is explicitly distinguished
from the complete physical-interval coverage of the original four controllers.

## Declared omissions and interpretation

Omit paid-query observation snapshots/interleaving, monitor events/features,
detailed repair metadata and raw trace indices; retain exact query costs and
physical repair membership. Replace separate object/achieved-goal/desired-goal
vectors with geometric goal error. World translation and per-step evaluator
success were already absent upstream. Full original evidence remains archived.

Recorded physical-boundary states are training evidence. They are not free
observations during deployment: a generated controller must explicitly pay for
new State queries. Case/program indices align evidence with source code and
must not become deployment dispatch keys. Host fault timing and scene seeds
are excluded. Whole-episode labels do not establish individual repair effects.

## Verification and use

The builder verifies sealed source artifacts, bound raw evidence, full coverage,
and every retained field against the uncompressed normalized data. Independent
validation checks integer-unit precision, shared-clock costs, both-arm features
and dispositions. Tests reject corrupted geometry/costs, unsupported efficacy
labels and missing query accounting, and verify input data is unchanged.

The existing historical synthesis system/tool provide a concrete wire-envelope
size check, including JSON escaping and tool definitions. This is not a frozen
new generation experiment: the next request must recheck its actual contract,
strong comparator, matched-budget controls and byte size. No automatic
truncation or cherry-picked failure subset is permitted to make it fit.

Build with `scripts/prepare_recovery_feedback_projection.py --out OUTPUT.json`.
The artifact records exact implementation/source hashes, coverage, rounding
errors and request size. Preparation consumes zero model calls and zero new
native attempts.
