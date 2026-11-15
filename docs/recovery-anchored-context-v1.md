# Context-supported recovery with a preserved baseline

This next-version reliability component is separate from the frozen joint v1
pilot and independent-search experiment. It is not yet a demonstrated method
improvement. The v1 calibration exposed two missed beneficial interventions:
NeedlePick source 0, scene 1733, clean and strong. At the final delivery move,
the object was already held and simple continuation completed the task in two
additional physical steps. The learned controller did not intervene.

The relevant simple-body leaf contained only two negative training scene
clusters with empty cached grippers and two arms. The held-object/single-arm
calibration state was inside every marginal feature range but had no matching
joint categorical context in that leaf. Global box coverage was insufficient.

## Selection rule

Keep the original fitted tree and add per-leaf coverage for the tuple
`(reached, closed_jaw, cached_holding, two_arm_fraction)`. Require at least two
distinct training scene clusters with the same tuple in the same leaf, as well
as the original numeric support bounds. The sealed coverage artifact binds the
exact recovery body, model and unconditional paired training samples. Refit
reconstruction must match exactly. Use the original WSL Python fitting runtime:
Windows Python 3.12 produced different floating-point tree aggregates from the
stored model and was rejected; no tolerance or resealing bypass was added.

When the original simple guard fires but its effect lacks context support,
execute the original simple body. An optimistic alternative cannot override
that unknown baseline effect. Otherwise compare continuation (effect zero),
the active supported baseline and eligible supported alternatives. Switch only
on a strictly higher estimated effect. Ties retain the baseline; other ties use
identifier order. The original minimum of two positive scene clusters remains
in force for learned alternatives, including the rare generated regrasp body.
Both fixed-library and generated-library comparators use this exact selector.

Effects remain estimates of a single intervention followed by the unmonitored
suffix. Shared-leaf estimates, repeated deployment and changing state
distributions can still cause errors. Context coverage is an empirical
heuristic, not a confidence interval or a population safety guarantee.

## Relationship to existing work

[SPIBB (ICML 2019)](https://proceedings.mlr.press/v97/laroche19a.html) already
uses a baseline when uncertainty is high. We borrow that principle for a strong
comparator; this is not an implementation of SPIBB's MDP algorithm and does not
inherit its theoretical guarantee. The research hypothesis still concerns
jointly discovering new executable recovery behavior and its transferable
applicability, beyond a fixed recovery library.

## Validation boundary

Targeted checks cover unsupported-baseline retention, supported negative
effects, tie handling, rare positive evidence, body/evidence binding, compiled
selection parity and unchanged source suffixes/layouts on actual parents.
The two exposed calibration failures are regression fixtures, not fresh tests.

A separate six-episode diagnostic replays those two cases with simple recovery,
the context-supported fixed library and the context-supported generated
library. All applications and the diagnostic implementation are sealed before
execution. It uses the existing 50-step horizon, at most two recovery calls,
zero model calls, no retries and the native fixed-check transport. The existing
three-seed training data are reused without fitting to calibration outcomes.
Report all six results, native provenance, physical trace comparison to simple
recovery, and trigger/selector parity. This can establish a mechanism repair
only. Future training expansion and a new held-out split are still required.
