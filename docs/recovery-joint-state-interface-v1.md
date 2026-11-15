# Joint program-state and physical recovery: experimental interface

The compiler composes the explicit shadow-binding interface with the paired
endpoint-body interface. All arms recompute the same observation-derived slices
before the same original moves. At one selected single-arm source statement,
an intervention may commit a specified subset of fresh bindings; after that
original move, it may invoke a specified physical recovery body. Before and
after that site, the same fixed continuation policy applies.

The four treatments are empty commit / skip body, selected commit / skip body,
empty commit / physical body, and selected commit / physical body. Full-binding
refresh is an additional comparator, not a substitute for testing a useful
partial selection. All arms must pay for their shadow observations, endpoint
checks, body observations, physical steps and recovery invocations.

This is an ordered intervention: first refresh program state, then execute the
original move, then optionally repair its physical endpoint. Joint and
physical-only treatments need not reach the same endpoint, because their move
targets may differ. The required common state is the pre-commit boundary. For
a fixed memory selection, skip/force pairs must also match at the endpoint.
It would be incorrect to claim simultaneous interventions from the same
post-move state across different memory selections.

`JOINT_STATE_SITE` records old and shadow-fresh values before any selected
commit, the public execution clock and recovery count. `MEMORY_PATCH_EVENT`
records actual post-commit values. Existing physical monitor/body events retain
the body hash and native repair-step evidence. No additional query or motion is
introduced by these logs. A bimanual move may have a memory log but is not an
eligible physical-body intervention point; single-arm checkpoint numbering must
therefore be mapped explicitly from original source statements.

Source statement indices and variable names allocate experimental probes. They
are not a transferable policy. A learned method would require canonical source
dependency context, an explicit memory-selection rule, a physical recovery
program and a deployment decision based only on available observations and
remaining budget. This interface implements none of that learning by itself.

Before outcome comparisons, require native reference parity against the
corresponding empty-shadow/fixed-continuation controller and verify paired
pre-commit states, physical action prefixes, observations and invocation counts.
Select experimental sites without final success labels. Retain unavailable,
invalid and ineffective interventions in accounting. Pre-register cases,
selection rules, masks, physical bodies and complete-continuation budgets
before execution. Do not use the known fault time as a deployment input.

The scientific gate remains useful partial selection and/or useful new physical
code above the strongest fixed refresh/timing/recovery controls, followed by
unseen-source and scene evaluation. Replacing this interface with an algorithm
name does not meet that gate. This file documents an unvalidated composition;
the native factorial study has not yet been run.
