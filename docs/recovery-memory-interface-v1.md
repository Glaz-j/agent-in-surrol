# Explicit binding edits for counterfactual program-state repair

This compiler adds a missing experimental operation: recompute an original
observation-derived dependency slice in separate shadow bindings, then commit
only explicitly selected source bindings before the original motion statement.
The original statements, motion expressions, native horizon and existing
endpoint continuation remain unchanged. This is not a learned algorithm.

An intervention specifies a motion-statement index and selected binding names.
These identifiers allocate host-side experiments; they must not become inputs
to a claimed transferable deployment policy. An empty commit still executes
the same shadow observations as a nonempty commit. Public queries and observation
cache updates are therefore shared across paired memory interventions, and all
queries must be counted. Empty commit is not equivalent to the original
controller's observation budget or cached-state history.

All fresh values are computed before any selected original binding is replaced.
For example, refreshing `g` while retaining `high=g[2]+offset` can update a live
grasp location without moving an intentionally anchored reference height.
Refreshing both commits their jointly recomputed values. This differs from
arbitrarily skipping assignments during an in-place recipe replay.

Only the previously reviewed straight-line recipe subset is supported, with
additional alias checks. A shadow root must be independently assigned before
being read or indexed; `np.asarray` in a recipe and disabled array copying are
rejected. Unsupported aliases and source shapes fail compilation explicitly.
Source collisions with the reserved shadow namespace also reject compilation.
This is a conservative interface contract, not a complete proof of Python purity.

The compiler logs selected names and before/fresh numeric values or public
observation fields. It does not expose evaluator success in the patch log and
does not give generated physical bodies arbitrary source-global access. It
currently selects bindings statically; no model-generated predicate, learned
applicability, variable-renaming transfer result, native parity result or
joint physical/memory repair benefit has been established.

Next validation must compare empty/full commits with matched native baselines,
verify unselected mutable bindings remain unchanged, and pair memory-only,
physical-only and combined interventions at the same reached state. A subsequent
generation study needs canonical structural context and unseen-program tests;
renaming this explicit patch mechanism as a new algorithm is insufficient.
