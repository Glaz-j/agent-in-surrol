# Six-arm diagnostic of selective program-state and physical recovery

Freeze the twelve exposed cases: three original PSM programs, scene seeds 1802
and 1803, clean and the previously defined step-6 physical displacement. This
is development evidence, not unseen-source transfer or the final benchmark.
The original native 50-step horizon and two endpoint-recovery invocations remain.

Run twelve plain empty-shadow/simple-continuation references and twelve logged
joint-interface references. Require exact actions, semantic public-query traces,
initial/final states, success, steps and query counts between each reference
pair. If any fails, stop after these 24 attempts and keep that failed gate.

From each logged reference, select at most one single-arm source move. The
partial mask is a fixed syntactic rule: numeric positions copied directly from
public grasp/object/tool/placement/goal fields, optionally wrapped in an array
or sequence constructor. Do not update state objects, orientation, computed
heights, offsets or compound derived waypoints. This rule is a comparator; it
does not claim to infer task intent or to learn a transferable repair.

Choose the first executed eligible source site whose partial mask is nonempty
and a proper subset of the full refresh roots, whose old/fresh position
difference is at least **1 mm** in physical units, and which has remaining
native time and fewer than two previous recovery invocations. Require a unique
public move call at the recorded step to bind the paired trace cursor. The
selection may inspect the recorded reference trajectory, but may not use final
outcomes, task labels, scene seeds, evaluator success or the fault schedule.
Record every considered site's eligibility/reason. No fallback or threshold
adjustment is allowed when no site qualifies.

For every selected case, compile all six treatments before running any:

| Binding commit at selected site | Selected endpoint treatment |
|---|---|
| None | Skip / force existing simple physical body |
| Direct-position partial mask | Skip / force existing simple physical body |
| All roots in the dependency slice | Skip / force existing simple physical body |

Every treatment pays for the same shadow observation recipes at all source
motion sites. Only the selected binding commit differs. Before the selected
endpoint and after it, fixed simple continuation remains available under the
same original invocation cap. Skipping the selected body consumes no recovery
invocation. Forcing may execute zero physical steps if the source move already
reached its endpoint, but still pays native invocation/observation costs. If
the original move terminates the episode or exhausts its budget, record that
the selected endpoint was unavailable; keep its outcome and cost.

The ordering is commit, original move, endpoint body, unchanged continuation.
All six arms must have exactly the reference's public trace, complete host
physical state, prior decisions and actions before the commit. Within each
memory mask, skip/force must additionally match at the endpoint. Do not demand
equal endpoints across different masks: changing the original target is an
intended part of the intervention. Verify actual before/fresh/after values and
the exact physical body hash, invocation and physical-step evidence.

Maximum new cost is **96 native attempts**, zero model calls, one worker and
no retries: 24 references plus six probes for each of up to twelve selected
cases. Missing sites remain in the scheduled twelve-case denominator. Report
availability separately and never label a selected-only success fraction as
the full benchmark. Retain invalid, nonapplied and ineffective trials; report
all costs including the two reference groups. Prior experiments and discovery
are additional costs.

Report all six-arm outcomes and paired gains/regressions, including partial
versus full refresh and the interaction with physical continuation. The frozen
diagnostic does not admit a learned method or trigger a larger benchmark.
Even positive results require comparison to the strongest fixed refresh/timing
controllers, equal-access generated repair, independent search and unseen-source
evaluation before an algorithmic contribution is established.
