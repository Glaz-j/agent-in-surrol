# First Astra recovery-body proposals

The single planned request returned two valid bodies, both compiled without
modification against all three training source programs. The
[complete generation audit](../results/recovery-joint-initial-proposals-v1-20261115/final-audit.json)
passes prompt reconstruction, model receipt, provider usage, budget accounting
and compilation reconstruction. No native episode has executed either body.

The paid request reports **32,149 input tokens + 4,112 output tokens = 36,261
tokens**, with zero cached input tokens and 1,552 reasoning output tokens
(included in output, not added again). One request was charged, with no retry.
These discovery costs remain attached if subsequent pilots reuse the code.

## Proposed behaviors

- `contact_completion_with_phase_reserve_v1`: short batches of motion complete
  a contact approach or held-object delivery. It refreshes state and estimates
  a reserve for the remaining grasp/lift/transport/release sequence. It declines
  geometry or budget conditions outside its internal guard.
- `vertical_empty_lift_reacquisition_v1`: for a single arm that has lifted
  without holding the object, attempt a bounded descent to the current grasp
  point, closure and return to the original lift height. It estimates remaining
  delivery/settling cost before attempting the sequence and excludes bimanual
  recovery and large lateral/angular mismatch.

The exact code, rationale and stated failure boundaries are preserved in the
[submission](../runs/recovery-joint-initial-proposals-v1-20261115/proposals/0/submission.json).
These descriptions summarize proposed control logic, not observed physical
effects. Compilation does not establish successful recovery or absence of
regressions. Neither body has fitted applicability yet.

## Next empirical step

Evaluate each exact body using unconditional fresh-state probes with the full
unmonitored continuation. Learn applicability from those new labels, then test
repeated deployment and compare with simple recovery, the historical body and a
fixed library using the same learned selector. Use disjoint calibration and
screening scenes; retain all failed attempts and generation costs.

The request used all nine exposed historical development cases and all 39
single-check labels, explicitly identified as gated by the old monitor. It did
not use withheld outcomes. It is an initialization call, not one of the three
independent searches and not a complete joint generation/learning loop.
