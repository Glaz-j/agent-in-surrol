# Independent search controls: implementation design

Status: **design only, not an admitted or executed experiment**. This document
records the proposal-view isolation and discovery schedule now implemented in
`repro/recovery_search/feedback_controls.py` and `search_design.py`. No Astra
inference has been issued for this design. Native dispatch and independent audit
are now implemented by `run_recovery_independent_search.py` and
`report_recovery_independent_search.py`; their disjoint scene split and screening
gate are specified in `recovery-independent-search-protocol-v1.md`. Native
preflight and manifest preparation have completed; admission is still required
before search execution. The historical ablation and fixed-pool protocols retain
their existing hashes and gates. Current evidence is recorded in
`recovery-discovery-progress-20261115.md`.

## Scientific comparisons

The primary question is whether fresh generation searches repeatedly discover
effective programs, and whether the execution evidence actually improves their
proposals. Three independent searches are the initial cohort. Each search starts
from the same historical seed candidate and common training context, makes its
own model requests, and maintains its own candidate lineage and budget ledger.
Scene variation is a separate axis. The provider interface exposes no sampling
seed here; a repetition index is not an asserted LLM random seed or engine
attestation. Independence is conditional on the shared starting evidence.
This controlled protocol changes proposal feedback presentation from the old
score-ranked archive to the preceding round's submission-order candidates. It
must be labelled as a new search protocol, not an exact replay of the historical
search policy. Reproducing the historical winner's fixed deployment remains the
separate 220-case ablation requirement.

| Arm | Proposal feedback | Physical acquisition | New candidates |
|---|---|---|---:|
| matched_random | Own completed previous round | Historical random rule | 4 |
| matched_active | Own completed previous round | Historical adaptive rule | 4 |
| no_feedback | None | Same random diagnostic schedule | 4 |
| static_guidance | Fixed advice written before execution | Same random diagnostic schedule | 4 |
| mismatched_random | Another matched-random search's previous-round packet | Same random diagnostic schedule | 4 |
| budgeted_resampling | None; more fresh proposals | Common warm evaluation and layout parity only | Up to 24 |

The first five arms use two proposal rounds, two candidates per request. The
historical native acquisition routine includes warm and acquired counterexamples
and online model action probes, even for candidates deployed with fixed checks.
Retaining those probes preserves the existing mechanism comparison. Dropping
them would define a changed search, not a faithful search repeat.

The no-feedback/static arms in the matched schedule intentionally still pay for
diagnostics: they isolate whether providing those diagnostics to generation
helps. That is not an efficient resampling baseline. The sixth arm omits them
and spends the released capacity on additional model proposals, with the same
per-search hard ceilings. Both comparisons must be reported, including failures,
unused capacity and unknown costs. Request-count ceilings do not imply equal
token, monetary or wall-clock expenditure; those are measured separately.

## Preventing outcome leakage

The common training context has a strict field allowlist. Outcome-free proposals
receive that context, the common seed, the fixed instruction and previously
used candidate identifiers from raw schema-valid model submissions. They receive
no winner-selected code, eligibility flags, execution scores, traces or fitted
models. Candidate identifiers remain reserved even if native compilation or
layout parity subsequently fails. Invalid provider submissions consume their
request slot and do not produce invented candidates or automatic retries.

Feedback packets include both candidates from the preceding round in submission
order, including a rejected candidate's actual rejection status. The packet
builder never selects candidates by score. Within an admitted candidate, the
existing bounded counterexample selection and paired-action evidence are kept;
this is an explicit source of outcome-dependent information in feedback arms.
Packet verification reconstructs excerpts from pinned development records,
pair files, raw results and native message files. It is not a substitute for the
study's separate native execution and cost audit.

Request planning measures the actual UTF-8 structured request against the
128,000-byte transport ceiling before reserving a model-call slot. When paired
executions contain identical source code, the control explicitly references the
monitored source instead of duplicating it. The fixed excerpt ladder is three
examples with 4,000 characters per episode, then two with 2,500, then one with
1,200. Every attempted request size and the selected packet are returned for
archiving. Source code and outcomes are never truncated. An unshrinkable request
fails before inference, without inventing a provider attempt. The real historical
packet exceeded the ceiling before this change; actual-request and oversized-
context tests now cover this path.

Wrong-feedback control exchanges a **whole packet**, including its actual code,
execution evidence and measured outcomes. No trace is relabelled as an execution
of different code, and no false success label is constructed. This tests the
specificity of feedback to the current search trajectory; it is not a test of
adversarially corrupted scalar labels. Donor identity and experimental arm labels
are stored host-side, not added as extra instructions to the model.

At round zero, feedback arms share the same seed packet: there is no meaningful
mismatch yet. At later rounds, repetition 0 receives repetition 1's matched-random
packet, 1 receives 2's, and 2 receives 0's. Complete the preceding round across
the cohort before issuing dependent requests. A ten-search extension preserves
these first three donors and adds a separate cycle over repetitions 3 through 9.
Do not retroactively change the first three experiments. Mismatched outcomes are
dependent on donor searches; do not analyse those arms as independent samples.

## Discovery budget derivation

There are three source programs and three warm conditions, giving nine warm
episodes. Each candidate receives at most two diagnostic checkpoints per case.
The historical routine therefore requires at most:

- Four nine-case matrices: control, unsplit parity, fixed recovery and auxiliary.
- 57 warm action probes: at most 54 check/repair/refresh probes plus three model
  probes. Ineligible refresh probes may be omitted.
- Nine acquired conditions, each with control and fixed-recovery executions.
- At most 54 additional non-model action probes on acquired conditions.

This totals **165 native attempts and three model probes per candidate**. Four
candidates plus two proposal requests give **660 native attempts and 14 model
requests per search**. Every arm receives a separate ledger with those ceilings;
unused slots cannot silently move between arms or repetitions.

Budgeted resampling uses three nine-case matrices per candidate and no action
probes. Twelve two-candidate proposal requests use at most **648 native attempts
and 12 model requests**. Selection uses the same warm fixed-policy outcomes as
the matched-schedule arms, with original and common seed fallbacks. All proposed
candidates, not merely the eventual winner, count toward discovery cost.

Shared initialization costs at most **102 native attempts and 12 model requests**:
original/maximal-layout parity, three seed matrices, warm probes, and possible
model calls by the seed's learned auxiliary policy. Charge this once in actual
total expenditure and disclose any amortization used in per-search tables.

For three repetitions across all six arms, the enumerated discovery schedule
has an upper bound of **11,946 native attempts and 258 model requests**. The sum
of separate hard ceilings is 11,982 and 264. These are caps, not target usage,
and exclude confirmation/deployment. They must not be reported as completed
experiments. Independent screening budgets and gate thresholds are specified by
the execution protocol and must be frozen in its manifest before any proposal
is sent.

## Execution and advancement still required

The runner must verify the complete historical ablation and fixed-pool audit,
freeze fresh development and independent screening scenes, publish its manifest,
and reconstruct each packet's record order from the corresponding immutable
submission. No test/confirmation data may feed proposal construction or winner
selection. Freeze every selected program before screening any of them. Failed
and worst repetitions remain in aggregate reports alongside mean and spread.

The initial three searches are a screening cohort, not enough to establish a
small statistical advantage. A ten-search extension must retain the initial
three and its stated selection gate. Cross-program transfer, a new ten-task by
ten-scene normal test, separate disturbance sets and conditional second-environment
validation remain part of the larger research objective. This design does not
claim any of those requirements have been completed.
