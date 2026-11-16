# Complete runtime continuation interface qualification

All twelve applications compile: six native source programs, each with a
read-only future-operation sequence and with an explicit unknown-context mask.
All thirty source-move sites have complete static descriptions in these six
programs. Unknown control flow elsewhere remains explicitly partial. Seven
tests pass in the pinned environment, including variable/coordinate invariance,
unknown-flow barriers, same-statement observation rejection, native compilation,
source restoration and local-access restrictions.

Both variants keep the fixed regrasp body/predicate and full progress wrapper
unchanged. The supplied metadata is ignored by these fixed bodies. The frozen
check runs every source on seed 52000, clean and fault14: 12 cases per variant,
**24 new native attempts**, zero model calls and no retries. All **24/24 pass
the complete native parity audit**, consuming 998 physical steps and 298 paid
queries, with no unknown costs. Both context variants preserve the same
11/12 task outcomes of their paired full-progress references (22/24 total);
this is fidelity evidence, not a new success-rate improvement.

Required parity includes initial/final states, all physical actions, semantic
public traces, outcomes, physical/query costs, progress decisions and original
monitor events. Recorded runtime context must match source extraction or the
declared unknown mask. This is interface qualification, not evidence that
continuation metadata improves recovery or a learned-method result.

The [sealed final audit](final-audit.json) binds all 865 raw run files. Every
physical action, final state, semantic public return, outcome, physical/query
cost and progress decision matches its reference. Original monitor events match
after removing only the new context field, and that field matches the declared
source sequence or unknown mask at every visited site. Logged wall time and
expanded event contents are not claimed identical.

This admits the interface to the separately frozen three-branch synthesis pilot:
matched feedback with runtime context, the same feedback with context-blind
generation, and no-outcome generation with context. It still does not establish
that the new input helps; those generated candidates require native evaluation.

[Protocol and descriptor semantics](../../docs/recovery-runtime-suffix-preflight-v1.md) /
[Frozen manifest](../../runs/recovery-runtime-suffix-preflight-v1-20261116/manifest.json)
