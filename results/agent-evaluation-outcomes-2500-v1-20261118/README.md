# Source-linked outcomes: 2,500-attempt snapshot

This index covers all published B0, B1 and B2 attempts, with no B3 observations.
Its [outcomes.json](outcomes.json) binds each native or adapter verdict, terminal
category, observed tool events and manual review to exact archived evidence.
[episode_events.csv](episode_events.csv) gives the flat per-attempt view.

There are 2,356 confirmed benchmark completions, 99 incomplete normal returns,
42 environment-horizon stops, two provider interruptions and one startup failure
with unknown native verdict. All **144** required manual reviews have validated
provenance and evidence locators; the review queue is empty. Provenance checks
do not establish counterfactual causality, and descriptive labels can overlap.

The [analysis release](../agent-evaluation-analysis-2500-v1-20261118/README.md)
supplies coverage, accounting, figures and reconstruction commands. The legacy
`native_success` field includes the frozen ActiveTrack adapter survival verdict;
see the [scoring contracts](../agent-evaluation-score-contract-v1-20261118/README.md).
The 2,700-attempt formal matrix is not yet complete. This immutable index does
not replace failures or infer outcomes for its remaining 200 attempts.
