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
