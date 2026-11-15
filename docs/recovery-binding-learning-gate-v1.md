# Decide whether single-binding evidence supports another synthesis round

Require complete accounting, all matched-prefix checks and the keep-control
trajectory qualification before treating the intervention matrix as training
data. Every applicable operation must be present. Failed or unmatched groups
remain in the report; they do not silently become usable negative labels.

Analyze two distinct comparisons:

1. At each binding, compare keep/full refresh and, for vectors, xy/z refresh.
   Report beneficial/harmful updates, all-failing groups, successful-action cost
   frontiers, and complete-trajectory equivalence. Faster failure is not a cost
   improvement. A marginal xy proxy means refreshing only the selected vector
   and keeping all other bindings; it is not the full fixed-xy controller.
2. Compare every valid complete continuation with the actual fixed-xy episode
   on the same original source and scenario. A synthesis opportunity requires
   additional completion, or at least 10% fewer total physical steps without
   more queries, or at least 10% fewer queries without more physical steps, with
   both controllers successful. These are oracle opportunities, not achieved
   learned-method gains. Report exact cases and operations rather than treating
   repeated binding allocations as independent task trials.

The diagnostic exporter includes canonical structural/current-state features,
the selected canonical binding index, and actual continuation outcomes/costs.
Source names, scene seeds, variable names and absolute coordinates remain in
provenance rather than model training inputs. All examples are development data.
Numeric values are not rounded into fabricated duplicate states or probabilities.

If no valid tested continuation improves the complete fixed-xy baseline, do not
call a generator merely to rediscover that rule. Reassess the intervention space,
observations or disturbance coverage. Conditional role changes and failures that
require physical recovery may be necessary; their specifications must precede
new candidate evaluation. No benchmark is changed retrospectively.

Any proposed multi-binding policy still needs direct joint execution: individual
effects are not assumed additive. Final admission additionally requires strong
fixed/holding-aware and direct-repair/random-search controls, independent
synthesis repeats, new-source transfer, and the requested full benchmark. This
analysis cannot establish those requirements by itself.
