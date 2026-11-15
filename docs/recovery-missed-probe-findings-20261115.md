# Recovery learning missed useful intervention sites

The three preregistered diagnostic episodes all succeed with one check at the
previously omitted checkpoint. The same compiled programs fail without an
intervention. The [complete diagnostic audit](../results/recovery-missed-probe-diagnostic-v1-20261115/final-audit.json)
passes native execution replay, cost accounting, initial pairing, exact physical
prefix equality and the selected action/checkpoint checks.

| Exposed training case | Old selected checkpoints | New single check | No intervention | Single check | Total steps |
|---|---|---:|---|---|---:|
| NeedlePick, scene 1300, mixed | 0, 2 | 1 | Failure | Success | 43 |
| BiPegTransfer, scene 1300, strong | 3, 6 | 2 | Failure | Success | 44 |
| BiPegTransfer, scene 1300, mixed | 3, 6 | 2 | Failure | Success | 46 |

Indices are zero-based native source boundaries. The new policy checks only the
listed point, invokes the existing monitor and repair, and continues at every
other point. All subsequent source code runs normally under the original shared
50-step limit. New cost is **three native episodes, 133 physical steps, 38 state
queries and zero model requests**. Historical controls retain their original
cost/provenance and are not presented as new executions.

These are all three warm development cases where the historical winner's fixed
policy improved over its no-intervention counterpart. They were deliberately
selected after observing that improvement. This is a targeted mechanism result,
not a 100% generalization rate or independent algorithm benchmark. It covers two
task/initial-scene pairs, including two perturbations of one BiPegTransfer scene.

## What the old learner actually observed

The [label-coverage reconstruction](../results/recovery-missed-probe-diagnostic-v1-20261115/historical-label-coverage-001.json)
checks all retained samples from the 11 audited learning records, including the
seed. It recomputes utility from native results and model costs, checks receipt
digests, initial pairing, checkpoint/action/features and pre-intervention applied
actions, and binds all inspected evidence by hash.

| Intervention action | Retained samples | Positive utility | Final-success gains | Final-success regressions |
|---|---:|---:|---:|---:|
| Check | 378 | 0 | 0 | 0 |
| Forced repair | 378 | 0 | 0 | 0 |
| Refresh | 126 | 0 | 0 | 0 |
| Online model repair | 32 | 8 | 8 | 0 |

One additional model-probe sample was excluded for unknown cost; it remains
listed as an exclusion. These are repeated observations across candidates,
conditions and checkpoints on shared source scenes, not 914 independent scenes.
The model and non-model subsets have different selection and cost, so this table
does not establish that model repair is the better policy.

For the historical winning candidate alone, all 84 retained non-model samples
have nonpositive utility and unchanged final success. Yet each of its three
omitted first physical recovery sites now produces a beneficial isolated check.
The new paired utility differences are 0.95, 0.99 and 0.99 under the historical
success/action/query cost formula. The old labels did not describe these useful
sites; fitting a more expressive classifier to the same labels would not create
the missing supervision.

## Consequences for the proposed algorithm

The diagnostic establishes a concrete sampling failure on these development
cases. It does not imply that every omitted point is valuable, or that all
multi-intervention interactions have been explained. Selecting the most visible
late failure and a distant second checkpoint can miss an earlier action that
would have prevented the failure.

The next joint synthesis/applicability study should therefore compare the old
selector against coverage of all legal checkpoints on small development cases,
then test how to obtain useful labels under the same physical-trial budget.
Labels must retain whole-continuation success and cost, and specify what policy
runs after the intervention. Only after observing those effects should the
method fit applicability regions or request a new multi-step recovery program.
The latter is needed when current behaviors fail, not simply when the training
sampler never tried them at the useful state.

This is a development requirement, not a new novelty claim for counterfactual
replay or active experiment selection. Existing fixed-library/learned-trigger,
generated-code/fixed-trigger, random search and simple recovery controls remain
necessary. The already frozen fixed-pool and three-search protocols are unchanged;
the new evidence must not silently alter their sampling or feedback.
