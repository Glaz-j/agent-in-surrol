# Candidate test-allocation replay

Direction 9 begins with an offline replay on the complete four-arm/two-generation
candidate matrix. The selector and its constants are frozen before that matrix
is evaluated. Each task has up to eight valid programs; failed generation slots
still contribute to construction costs but provide no executable candidate.

The selectable evaluation pool uses known development seeds 0, 1 and 2, each
under all three v1 conditions (nine scenes). Seed 3's three conditions form an
unqueried probe for the selector. Seed 3 has been used historically: this is an
internal development probe, not independent confirmation. The selector receives
candidate IDs, scene IDs and a query callback, never the full outcome matrix.
Probe outcomes are accessed only after a program has been selected.

Compare round-robin uniform allocation, random remaining-pair allocation, and
a declared successive-halving heuristic at query caps 8, 16, 32 and 64. Every
method first evaluates every candidate on the same scene. Order scenes using
only the existing P0 calibration: failed P0 scenes first, then larger step counts.
No candidate's future result can influence the scene ordering. Halving eliminates
only after equal scene prefixes and may stop below its cap; report actual query
counts rather than describing the caps as identical realized cost.

Rank by average observed utility: failure gets zero, success gets
`1 - 0.01 * environment_steps / 50`. This makes successful completion dominate
any speed difference, with deterministic candidate-ID ties. Report probe success
and successful step counts alongside allocation cost. Also include the first
independent-generation program without any selection queries as a single-program
reference, charged only its own generation cost.

Sixteen random scheduler seeds measure allocation randomness on this one frozen
candidate pool; they are not sixteen model-generation replicates or robot scenes.
All candidate-generation costs, including invalid attempts, are charged to the
pool. Costs shared across replay methods/budgets must not be repeatedly summed.
This matrix was already evaluated to enable the comparison: query savings are
counterfactual counts, not measured wall-time savings from the current campaign.

The first prepared plan was superseded before any replay because integration
inspection found that candidate hashes live in the screening manifest rather
than audit summary rows. Preserve that unused plan for provenance. Use
`results/efficiency-recovery-20261112/allocation-plan-v2.json` for the corrected
frozen implementation. No candidate outcome informed this correction.

Entry points: `scripts/test_allocation.py`, `scripts/replay_test_allocation.py`.
The replay requires complete independent generation/screen audits and checks
their manifests, candidate identities and raw result hashes. Tests cover unique
queries, budgets, no reward for early failure, and invariance to unqueried data.

## Completed replay

The complete audited matrix supports 219 replay records: three tasks times
(four uniform caps, four halving caps, 64 random schedules and one single-program
reference). Every selected program and every unselected reference succeeds on
all three seed-3 probe conditions. Thus this probe does not distinguish the
methods' success reliability.

Uniform selection chooses the same program at caps 8/16/32/64 for each task.
Halving selects those same programs with actual query counts 8/16/22/36. Since
eight uniform queries already yield the same choice and probe behavior, the
larger-budget halving query reduction is not evidence of an advantage over the
small uniform baseline. Selected probe step totals are 72 for NeedlePick, 111
for PegTransfer and 92 for BiPegTransfer; random selection can be slightly worse
on the latter two. These scheduler repetitions share the same candidate and
scene data. The replay does not establish independent generalization, actual
wall-time savings, or a reason to add adaptive allocation to the final algorithm.
