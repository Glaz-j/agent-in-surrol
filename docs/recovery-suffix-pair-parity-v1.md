# Saved versus recomputed height: native source-pair parity preflight

Freeze the complete six-source inventory before execution. Enumerate every
saved scalar arithmetic expression containing a direct z-coordinate read and
used later as an explicit motion-target height. Reject cases with unproven
input stability, opaque control flow before the boundary, or compilation
failure. Preserve all ineligible sources and rejection reasons.

The transformation replaces only allocated later target-height uses with their
saved defining expression. The original definition and all other source
statements remain. This is equivalent in the supported numeric interpretation
when those inputs stay unchanged; a native parity check is still mandatory.
No new state queries, robot actions, task goals, recovery code or altered
step caps are introduced. It deliberately changes which Python binding a
future memory intervention would affect.

The inventory on the six exposed development sources contains four eligible
pairs: source 100 PegTransfer and BiPegTransfer, and source 101 NeedlePick and
PegTransfer. Source 100 NeedlePick and source 101 BiPegTransfer have no eligible
saved scalar-height definition. Each eligible pair runs its original snapshot
program and its inlined version once on the original generation scene (4100
for source 100, 4101 for source 101), for **eight native attempts**, zero model
calls. Both variants retain the native 50-step horizon. No retries or seed
replacement are allowed. All failures and rejected cases remain recorded.

Audit actual native dispatch, complete actions, public calls and their returned
values, final state, task success, physical steps and public query counts.
Exclude only measured call wall time when comparing public traces. At the
first rewritten motion, verify the complete common physical/public prefix,
the source-to-call mapping, current state and motion arguments. Do not treat
unreached boundaries as matching examples.

This stage acquires no recovery-effect labels. If parity fails, retain the
failure and do not use that pair for a supposedly matched effect comparison.
If parity passes, design and freeze a separate intervention allocation with
the strongest simple recovery and binding controls before native execution.
Parity on these scenes establishes neither recovery benefit nor general
semantics equivalence, independent discovery stability, or source transfer.

Publish the constructor, runner, this protocol, complete inventory and manifest
before the first native attempt. The six-source denominator stays visible even
when only four sources admit this construction.
