# Controller-choice headroom on the complete source-pair study

This is a post-analysis specification for the already frozen 64-slot fixed
controller study. It changes no native experiment, candidate, allocation,
success criterion, or admission gate. It was added while execution was live;
it is not a preregistered outcome metric. It incurs no new robot/model calls.

The executable analysis is
`scripts/analyze_suffix_control_crossings.py`. It requires the complete audited
matrix and verifies its implementation and raw evidence through the existing
remaining-context analyzer. All four source pairs, both conditions, both source
variants and all four controllers remain in the report.

For each source pair and condition, report the successful controllers for each
variant. A strict completion crossing means controller A succeeds only on the
snapshot variant and B succeeds only on the inline variant, or vice versa.
Also report controllers that succeed on both. A crossing between weaker arms
does not demonstrate a need for conditioning if a third controller succeeds
on both variants.

Compare an explicitly hindsight oracle, allowed to choose a controller per
variant, with the best single controller for the pair. Their completion-count
difference measures finite-library choice headroom on these two exposed cases.
It is not a measured learned-policy improvement, held-out success rate, or
evidence of search efficiency. Different best controllers across different
tasks do not themselves establish that source continuation information matters.

For costs, use only successful full-task executions. Report Pareto dominance
in realized physical steps and public queries, with at least one strict
improvement. A cost crossing requires opposite dominance on the two variants.
Do not combine incomparable costs with an outcome-chosen weight or interpret
early failures as efficient recoveries. Ties remain ties.

Include actual recovery invocation counts and whether the changed source
expression is still used in a future motion. This is a necessary scope check,
not proof of a local mechanism. Whole-controller trajectories can arrive at
different intermediate states, have different earlier variable writes, and
incur different observation costs. Therefore every row explicitly states that
a matched-boundary causal effect has not been established.

Use positive choice headroom only to motivate the separately frozen matched
boundary experiment described in `recovery-suffix-mechanism-pilot-v1.md`.
Zero headroom rules out a completion-selection advantage for this library on
this pair and condition; it does not rule out other recovery programs. Neither
case admits a learned algorithm to the final benchmark.

## Shared observable boundaries

`scripts/analyze_suffix_control_boundaries.py` separately examines all four
same-controller variant pairs and all six controller-pair quartets for each
source/condition: 80 comparisons in total. It locates the first differing
public call after an exact common trace prefix, excluding only wall time.
It checks initial scene/observation hashes, the complete public boundary state
for every arm, the clock, and every requested/applied action before that clock.
Exhausted traces and completely identical traces do not supply a divergence
boundary. A matching endpoint alone cannot replace a matching action prefix.

These are observable-prefix witnesses, not an assertion that all simulator
internal state or program memory matches. The first differing call may be an
extra observation, a source motion, or a recovery action; it is not automatically
a preallocated intervention site. The report therefore never labels a matched
local treatment effect. It supplies concrete timing and prefix evidence for
deciding whether a later local experiment can be constructed.

The boundary report also joins every audited recovery to its actual physical
call intervals using the existing tested recovery-witness extractor. It records
attachment changes at primitive boundaries and remaining native steps after
each intervention. It does not infer unobserved within-primitive contacts.
