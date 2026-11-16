# Fixed progress-aware motion control: complete development comparison

This is a stronger fixed comparator for automatic recovery-program discovery.
It is not a learned method, a new synthesis result or a transfer experiment.
Preparation requires the complete corrected segmentation preflight to pass all
48 action/state/return/cost parity checks, with its sealed raw evidence intact.

## Frozen rule

Keep the original source programs, direct fixed regrasp body, monitor, two-repair
cap, 50-step episode horizon and legal speeds. Use the qualified two-step
segmentation only for angle-free single-arm moves with caps above two steps.
Explicit rotations, simultaneous-arm motion and gripper calls retain their
native execution. Query no private state, fault schedule, task name or evaluator
success for decisions.

After a complete two-step chunk, if the move is unfinished and nonterminal,
there is remaining call budget, the requested gripper is closed, and net tip
displacement is at most 0.5 mm, pay for one fresh public State query. End this
move early only when that query confirms holding and the episode remains live.
Otherwise continue the original move budget. A query that does not trigger a
stop still counts in the cost. No uncharged State observation is available.

Remember the stopped move's target, arm, gripper, rotation, tolerance and speed.
If exactly that move is requested again with a splittable budget before any
other physical command, return its unchanged endpoint with zero steps and the
new requested cap. Pure state queries do not invalidate this record; any
different move, gripper command or simultaneous-arm command does. This prevents
the unchanged fixed endpoint recovery from immediately repeating the stalled
target. It does not declare success or change the source's next statement.

Both early yielding and identical-target suppression are one prospectively
declared fixed controller. Their isolated causal contributions are not measured
by this screen. A zero-step return is justified only by its exact public-history
condition; its usefulness still depends on whole-task outcomes.

## Schedule and cost

Use the entire existing 48-case development grid: six original programs (two
sources for each of three tasks), both scene seeds 52000 and 52001, and clean
conditions plus jaw-open disturbances starting at steps 14, 22 and 30. Each
disturbance lasts three physical steps. These are six physical task/scene
clusters, not 48 independent scenes. Baseline is the completed direct regrasp
controller: 35/48, with 12/12 clean successes. Preserve every failed or inactive
fault case; do not select only the four previously observed attachment-gain
failures.

Reserve 48 new native attempts and zero model calls. No automatic retries. Keep
all physical steps, public queries, runtime failures and unknown costs. V1
segmentation startup failures and corrected v2 qualification costs remain
separate inherited evidence. Final reserved evaluation scenes remain unused.

## Evidence and decision

The journal records every actual public native call and every top-level Move
return, including empty native spans for repeated-target suppression. The
auditor re-executes the fixed decision logic against only the recorded native
trace. Any extra query/action, changed command, missing observation, altered
decision or incorrect aggregate return fails qualification. A mock trace test
also rejects invented holding evidence and omitted paid observations.

In addition to the standard frozen job/ledger/physical-fault audit, require:

- Initial scene and observation equality with the paired baseline.
- Identical physical action prefixes through the first early stop.
- Identical complete physical behavior when no early stop occurs.
- Complete accounting of all additional state queries and zero-step returns.
- All 48 outcomes and condition-specific totals, plus gains and regressions.

Compare costs on jointly successful episodes; shorter failures are not an
efficiency gain. The existing gate requires no regressions and either new
completions or at least 10% savings on one cost axis without worsening the other.
Passing that development gate can motivate a fixed-controller transfer screen;
it cannot admit a learned recovery algorithm. Future generated interruption and
recovery programs must beat this comparator at matched discovery and execution
budgets, including independent source-program transfer.

Prepare, publish, execute and audit with
`scripts/run_motion_progress_control.py --out RUN_DIR` and `--prepare`, `--run`,
or `--audit REPORT_PATH`, respectively. Frozen controller code is not edited in
place after preparation.
