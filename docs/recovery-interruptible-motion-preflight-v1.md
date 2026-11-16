# Frozen angle-free motion segmentation transparency preflight

This preflight qualifies an execution interface for future recovery synthesis.
It is not an enabled recovery method or an efficacy experiment.

## Scope and frozen budget

Replay **all 48 direct-fixed-regrasp cases** from the completed failure
distribution: six unchanged source programs, two scene seeds (52000, 52001),
clean conditions and three-step jaw-open faults starting at 14, 22 and 30.
The 48 cases share six physical task/scene clusters. Keep all failures, inactive
faults and runtime errors. There are 48 native attempts, zero model calls and
zero automatic retries. All episodes retain the native 50-step horizon, speed
caps, two-repair ceiling, repair body, monitor and source code.

The paired reference is the published direct regrasp result (35/48, 2,050
physical steps, 609 public state queries). These values are a reference, not an
assumed result for this preflight. Reserved final test scenes are not used.

## Interface

An instance-local wrapper divides angle-free single-arm `move_to` calls with
budgets above two steps into successive calls of at most two steps. Targets,
gripper commands, tolerances, speed and arm remain identical. It stops when the
native return reports reaching the target, termination, truncation, or fewer
steps than allocated. The returned object has the native Move type and final
fields, the original start position/cap, and the sum of consumed physical steps.
No state queries or new controller decisions are added in this mode.

Calls with explicit yaw/pitch targets are delegated intact because the native
servo maintains a rotation-stall counter within a call. Naively splitting them
resets that counter and can change execution. `move_to_both` and gripper calls
remain untouched; both arms continue sharing one physical clock. This declares
the supported segmentation domain rather than claiming arbitrary native calls
can be interrupted transparently.

The native adapter, simulator, original candidate validation and sandbox remain
unchanged. The experiment worker installs the public-API wrapper before replay;
its source and all dependencies are pinned in the manifest. This is an explicit
middleware change, not an unreported modification of the native baseline.

## Required evidence and gate

Every attempt uses the existing native budget ledger, independent process
receipt, physical-action/fault ledger and complete raw evidence. Every original
move records its input, all chunk returns and the aggregate public return.
The auditor reconstructs original call boundaries, checks all chunk inputs,
allocations and stop decisions, and compares the coalesced public trace to the
reference. Runtime exceptions cannot qualify as task failures with parity.

Admission requires all 48 cases to match on:

- Initial scene and observation hashes, success, physical steps and query count.
- Every requested/applied physical action and the final public state.
- Every public trace entry after documented call coalescing, including original
  Move arguments, aggregate return, boundary states and all state queries.
- Complete frozen job, matrix, ledger and raw-file accounting.

Raw primitive call counts and wall time may change due to segmentation and must
not be described as identical. There is no free intermediate State observation:
future state-dependent decisions must explicitly query and pay for it. Only
public Move results are available without an added State query at chunk returns.

Any parity failure stops admission of this version; retain all costs and evidence.
Do not fix the frozen implementation in place or rerun failed attempts. After
parity, a separately frozen study may compare a fixed stagnation-aware rule and
generated interruption/recovery decisions. A working interface alone establishes
neither novel recovery capability nor transferable applicability conditions.

## Reproduction

Prepare, publish the frozen manifest, run, then audit in the pinned native WSL
environment using `scripts/run_interruptible_motion_preflight.py --out RUN_DIR`
with `--prepare`, `--run`, and `--audit REPORT_PATH`, respectively.
