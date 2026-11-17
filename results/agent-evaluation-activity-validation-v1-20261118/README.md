# Validation of observed agent-mechanism summaries

The unpinned postprocessing analyzer now exports actual request-role and
explicit-planning counts in each configuration's `mechanism_activity` field
and in `mechanism_activity.csv`. This changes no formal agent, prompt, scene,
schedule, budget, result or statistical comparison. No model or simulator runs
were added.

The [validation receipt](validation.json) binds the previous and updated
analyzers, new counterexample tests, and the exact **2,240-attempt** aggregate
at data release `f553c1fadd`. Removing the newly added activity field and source
identity leaves every previous analysis field exactly equal. Thus completion,
usage, timings, curves, generation patterns and the interim withholding of
confirmatory comparisons are unchanged.

On this bound snapshot, all 448 ReAct attempts have observed planning counts,
totaling 486 visible planning actions. CaP has 448 attempts and zero
`helper_generation` requests. These are realized-use observations, not estimates
of unobserved model reasoning. Recursive helper generation remains available;
its absence in these attempts does not imply that code-internal feedback loops
were unavailable or that the hierarchical mechanism itself was evaluated in use.
The full-matrix paper must regenerate these counts after all attempts finish.

The postprocessor validates that request-role counts sum to the audited client
request count. It distinguishes missing ReAct planning observations from zero
actions, and marks explicit planning inapplicable to other interfaces rather
than presenting it as a missing or failed mechanism. Helper requests and
episodes using them have separate counts. Failed attempts remain included.

```bash
python -m unittest tests.test_agent_evaluation_activity \
  tests.test_agent_evaluation_analysis tests.test_agent_evaluation_phases
```

All 13 targeted tests passed. Counterexamples cover missing versus zero
planning, several helper generations in one attempt, inapplicable planning,
retained failures and rejected inconsistent request/count records. A CLI run
on the bound 2,240-attempt snapshot also exported the new CSV. This is a
descriptive reporting extension, not a new hypothesis-test family or a
replacement for trace-level adaptation and failure reviews.
