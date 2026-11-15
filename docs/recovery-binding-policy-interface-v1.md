# Canonical binding-policy interface and native preflight

This interface lets a generated pure Python policy choose executable source
binding edits. It extends the fixed online comparator without changing source
motions, observation schedule, native horizon or simple endpoint recovery.
It is an implementation and hypothesis, not a validated learned contribution.

## Inputs and operations

At every supported original motion, the compiler recomputes the existing shadow
slice. A generated `policy(bindings, context)` receives one descriptor per root,
ordered by first source definition. Private original names remain in the compiler
and audit mapping only. Renaming source variables preserves the public input.

Descriptors contain observation fields, arithmetic operators, coordinate reads,
canonical dependency indices, direct uses in the current motion, later direct
uses until rebinding, and the number of intervening motion statements. These are
syntactic facts, not labels such as stale, intentional or safe. Dynamic inputs
contain fresh-minus-old changes normalized by world scale, holding observations,
observation ages and scalar/vector/observation shape. Absolute positions and
original values are absent. Scalar normalized changes are not necessarily lengths.
Context supplies remaining horizon, remaining update slots, whether the motion
is single-arm, and its explicit open-jaw command. Static remaining source uses
are available; future executed trajectories and outcomes are not.

Return one operation per input binding:

- `keep`: retain the original value.
- `refresh`: use the independently shadow-recomputed value.
- `refresh_xy`: for a three-vector, replace x/y and retain z.
- `refresh_z`: for a three-vector, replace z and retain x/y.

Component edits copy the original list, tuple or NumPy array, preserving its
container type and leaving both original and fresh inputs unmodified. Scalar
and observation-object roots support only keep/refresh. A nonempty edit consumes
one update slot even if numeric values happen to be equal. The whole episode has
one slot. A policy may wait for a later site, including a supported bimanual
motion. Exhausted horizon or update budget requires all keep. No extra physical
recovery invocation is granted by a binding edit.

The policy has no robot/file/network/compiler-state access. Its input/output,
free names and bounded iteration forms are checked; invalid proposals consume
their model request and are not silently rewritten. The native candidate checker
remains in force. Generated code uses list comprehensions, not generator
expressions. Compiler-owned pure preparation expressions may be materialized
without changing the generated policy body.

## Frozen native preflight

Use six already exposed cases: the three development programs at scene seed
1802, each clean and with the existing scheduled displacement. Execute three
fixed bodies through the new interface: no edit, the previous direct-position
partial rule, and that same rule using `refresh_xy`. Total **18 native attempts,
zero model calls**, with no retries. All arms pay for the same shadow observations.

The no-edit and partial arms must exactly match their earlier online controls
in actions, semantic queries, final states and outcomes. The coordinate arm is
a write-contract check, not an algorithm admission test. Audit every ordered
operation against independently reconstructed public features and the actual
before/fresh/after binding snapshots. Reject truncated event evidence. Verify
native sources, receipts, all attempted cases, perturbation dispositions and
complete cost accounting. Keep the coordinate arm's task results, including
failures; preflight success means interface validity, not improved performance.

After this gate, freeze Astra proposal requests using paired development
continuation feedback and a no-outcome-feedback control. Retain all generated
candidates and failures. Native candidate evaluation, new source generation,
disjoint source/scene testing and the final benchmark require separate explicit
manifests. The existing fixed online partial rule remains a mandatory comparator.
