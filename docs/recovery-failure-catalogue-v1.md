# Paired failure catalogue for recovery synthesis

This read-only analysis supplements the frozen
[failure-distribution screen](recovery-failure-distribution-v1.md). It was
written while the original-controller arm was running, after observing initial
clean/fault outputs including a clean failure. It is not a pre-execution change
to that screen. The manifest, controller code, case order, denominator and
budgets remain unchanged. No additional execution or model call is requested.

The analyzer requires the completed, sealed primary audit, matching manifest,
terminal and auditor hashes, and every bound raw artifact. It retains all 192
slots and rejects incomplete or duplicate coverage. Invalid and unsupported
slots receive explicit dispositions, not physical failure labels.

For each controller, pair each fault case with that same controller's clean
run. Separate both-successful, fault-associated failure, both-failed, and
fault-associated success. A failure that already occurred without a fault is
not counted as a new fault-associated regression. Keep all twelve clean cases
and all 36 fault cases per controller, including the unsupported xy slots.

Classify the physical fault independently: window not reached, reached without
a changed command, changed command without a measured holding loss, or changed
command with a measured holding loss. A changed command can prevent grasp
acquisition without causing a true-to-false holding transition. Thus no observed
holding loss is not equivalent to no intervention. Where commands were never
changed, explicitly compare complete action sequences and final states against
clean execution; retain any mismatch for review.

Summarize positive-step repairs and holding transitions at primitive boundaries.
Distinguish completion without a positive-step repair, completion with repair,
failure without repair, failure after repair without attachment gain, and
failure after attachment gain. Retain the exact repair intervals, affected-arm
gains, measured loss clocks, final public state and raw trace paths. Boundary
observations cannot certify every within-call contact transition. Attachment
gain alone is not task completion or an isolated causal effect of recovery.

Verify whether the declared task/scene clusters actually have identical initial
scene and observation hashes across program sources, conditions and controllers.
Report all mismatches explicitly. Group failures beyond available fixed controls
without merging fully covered failures with missing-xy coverage. This catalogue
is the evidence for deciding what needs new physical recovery behavior; it is
not a learned recovery algorithm, a deployment selector, or a final benchmark.

Run only after the primary audit:

```
python scripts/analyze_recovery_failure_distribution.py --out results/recovery-failure-distribution-v1-20261116/failure-catalogue.json
```

Three focused tests cover preventing acquisition without holding loss,
pre-existing clean failures and invalid pairs, and attachment gains followed by
task failure. Native catalogue results are pending the ongoing 184-attempt run.
