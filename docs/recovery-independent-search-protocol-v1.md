# Independent recovery search and disjoint screening

This protocol implements the controlled search design in
`recovery-search-controls-design-v1.md`. It is not executed until a sealed root
manifest and an admission record are published. Admission requires the complete
historical ablation, exact original/full physical reproduction, and a valid
complete fixed-pool diagnostic. Positive diagnostic results are not required.

## Scope and splits

Run three independent proposal histories for each of six arms: matched feedback
with random acquisition, matched feedback with adaptive acquisition, no feedback,
fixed guidance, whole-packet mismatched feedback, and budgeted resampling.
Repetitions share the historical starting candidate and newly collected common
seed evidence, but issue fresh model requests and keep separate candidate
histories. Mismatched repetitions depend on their matched-random donors and must
not be analysed as independent feedback samples.

Development uses historical source programs 0, 1 and 2 with scene seed **1710**,
under clean, strong and mixed conditions: nine common warm cases. Search probes
may acquire three additional physical conditions per source program from the
existing bounded domain. Acquisition random seeds are 28101, 28102 and 28103,
shared across arms within each repetition. These are acquisition RNG seeds,
not provider-controlled LLM sampling seeds.

Independent screening uses source programs 3 through 12 and scene seeds **1711,
1712 and 1713**. All ten tasks receive three clean scenes; six PSM tasks also
receive strong and novel attenuation conditions. This gives **66 cases**: 30
clean, 18 strong and 18 novel. Initial scenes and source programs are disjoint
from development. Three PSM task families are also absent from development:
NeedleReach, GauzeRetrieve and NeedleRegrasp. Four ECM tasks use the declared
original-program fallback. Root-manifest seed inventories check previous explicit
seed use; prior SurRoL/task exposure remains disclosed.

This is a small screening cohort. The requested fresh final evaluation of ten
tasks by ten initial scenes, with disturbances separate, is a later experiment.
Do not label these 66 cases a replacement for that benchmark or reuse them as
an unseen final test after inspecting their outcomes.

## Execution and costs

The first five arms make two proposal requests of two candidates each. They use
the historical fixed-policy acquisition routine, including online model action
probes. Native control, recovery compilation and runtime remain unchanged. The
study-specific engine changes worker ledger routing to the actual reserved
subledger and checks its owner/limits before claiming an attempt.

Each search receives its own hard ceiling of **660 native attempts and 14 model
requests**. Budgeted resampling instead makes up to twelve two-candidate proposal
requests and evaluates only the none/unsplit/fixed warm matrices, spending at most
648 native attempts and 12 model requests. Invalid compilation/parity rejects a
candidate without recycling its spent slots. Every accepted schema-valid ID
remains reserved even when its execution later fails.

Shared initialization has a separate ceiling of 102 native attempts and 12 model
requests. Screening has **1,518 native attempts and zero model requests**, covering
18 selected search programs and five baselines on the same 66 scenes. The
baselines are original code, the shared seed with fixed checks, the historical
full winner, its action-only variant, and its action-plus-simple-recovery variant.
Their discovery costs remain historical and are not claimed to be zero.

Across all independent ledgers, the hard ceilings are **13,500 native attempts
and 264 model requests**; the enumerated schedule has a tighter maximum of
13,464 and 258. These are ceilings, not targets. Actual rollouts, failures,
model requests, known/unknown tokens, physical steps, state queries and time are
reported. Episode elapsed time includes model waiting and is not added again
to model-request elapsed time as if the two were disjoint costs.

No request is sent until its exact structured UTF-8 body fits the 128,000-byte
limit. The fixed excerpt ladder and explicit identical-source references from
the design apply. A prompt that cannot fit becomes a retained planning failure
with zero model attempts. Provider failures and invalid proposals consume their
actual reserved slot; there are no automatic retries or output repair.

## Information boundaries and selection

Feedback packets come from completed development rounds only. The runner and
auditor derive each packet's candidate list from the immutable corresponding
submission in birth order, including rejected candidates. Whole-packet mismatch
uses the next repetition's matched-random feedback, preserving its true code,
physical evidence and outcomes. Round-zero feedback is the common seed packet.
All prior-round donor packets are complete before dependent requests begin.

No-feedback and static-guidance proposals receive no scores, traces, selected
winner code or eligibility results. Previously used IDs come from unfiltered
schema-valid submissions. The budgeted resampling arm has the same information
restriction while using more candidate proposals. Runtime action probes and
generation proposal costs are separately attributable to each search owner.

Each arm selects from original code, the common seed and its generated candidates
using the same warm fixed-policy criterion: eligible native evidence and known
risk; most successes, fewest regressions, fewest observed silent failures, best
historical utility, then identifier tie-break. All 18 selections and the five
baselines are written to one immutable screening plan **before any screening
execution**. No screening score enters proposal generation or selection.

The independent auditor reconstructs exact request bytes, donor provenance,
candidate compilation, physical pairing, acquired conditions, probe plans,
scores, selection, all screening executions and cost ownership. It replays
runtime decisions against native traces. Audit coverage must equal all native
jobs, model requests and settled claims; a passed unit test is not a passed
experiment audit. The run must retain invalid outcomes and worst repetitions.

## Predeclared three-to-ten screening gate

Evaluate matched-random and matched-active separately. A search arm is eligible
for a ten-repetition extension only if all three repetitions:

- Have valid screening executions and fully known discovery costs.
- Beat the original program in total completed cases.
- Finish no more than one case below the action-plus-simple-recovery baseline.
- Introduce no clean-scene regression relative to the original program.
- Improve completion on at least one withheld PSM task family.

The difference between the best and worst repetition must be at most three
completed cases out of 66. The complete study's execution and cost audit must
also pass. The gate is a screening decision, not a significance test, evidence
that adaptive acquisition wins, or an automatic admission of a new algorithm.
Report matched-active versus matched-random and budgeted resampling per repetition,
including costs, irrespective of which arm passes this gate.

An extension requires a separately published admission and preserves the initial
three searches and their donor mapping. No already observed seed is relabelled
as unseen. The broader algorithm advancement requirement remains stronger:
jointly learned recovery code/applicability must beat random search and simple
recovery under common ceilings, or materially reduce discovery cost at comparable
completion, and demonstrate cross-program transfer. Multi-step synthesis,
applicability learning and independent-environment validation are not claimed by
this search-stability experiment.
