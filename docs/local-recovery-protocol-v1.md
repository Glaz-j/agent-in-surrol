# Verified-prefix diagnostics and generated recovery helpers

The diagnostic bank includes all six failed P0 stress-calibration cases. A fixed
rule chooses the first unfinished nonterminal movement with an object held,
otherwise the first unfinished nonterminal movement. All six failures have such
a checkpoint; no failure is excluded. A separate PegTransfer clean failure is
used only as a four-variant plumbing check.

Each diagnostic starts from a fresh native reset and executes the archived public
primitive prefix. Before intervention, its entire low-level action/trajectory
prefix and public state must equal the original native program's record. The
host additionally records all body poses, velocities, joints, constraints,
contacts and current observation. These physical checkpoint hashes must match
across independently reset alternatives and never enter model context.

Compare no intervention, at most two continuation steps, at most four steps,
and at most two steps at 1.30 times the previous displacement cap (respecting the
native maximum). Every continuation reserves two remaining episode steps. The
archived primitive suffix stays identical, including its target coordinates.
The no-intervention variant must reproduce the full native action sequence and
final public state. This is a controlled primitive counterfactual, not resumed
Python branching, a full restored simulator snapshot, or a causal proof that a
different general program would always succeed.

The six-case stress diagnostic passes all 24 audits. No intervention succeeds
in 0/6, two extra steps in 1/6, four extra steps in 4/6, and faster two-step
continuation in 4/6. Both BiPegTransfer cases remain failures under every option.
All 1,107 environment steps count, including 692 replayed prefix steps. The clean
four-variant smoke costs another 191 steps, of which 172 are replayed prefixes.
No wall-time or simulation-cost savings are claimed from this fresh-reset design.

## Recovery generation pilot

Freeze twelve requests: two independently generated task-indexed libraries
(one helper per task, six requests), plus one checkpoint-conditioned helper per
failed stress scene (six requests). Each library helper sees the public
checkpoints and fixed suffixes of its task; the conditioned control sees only
its own checkpoint. Each library replicate is evaluated separately, with no
per-scene oracle choice between them. This first retrieval rule is task-indexed,
not a learned general skill retriever; cross-task transfer remains untested.

Helpers use the native global `robo` and define exactly `recover(ctx)` in one
cell, with imports and that definition as the only module-level statements.
Context contains live public state, the unfinished primitive's arguments/result,
and a local step budget. The ordinary static candidate checker is required first;
the helper structure checker additionally rejects top-level execution, decorators,
default-argument calls and alternate signatures. All checks are operational
guards, not a formal safety proof.

Deployment executes each helper inside the native ArmToolkit sandbox after
prefix validation, with an environment-step guard of at most six extra steps
and at least two steps reserved for the suffix. The step guard is tested to
prevent an extra environment action and to restore the original backend method
even on an exception. Helper budget violations and exceptions must be retained
as failures of the recovery, not silently repaired.

The conditioned control is generated from the recorded checkpoint before this
offline diagnostic evaluation. Record its actual generation latency and usage,
but do not present this as a measured live end-to-end replanning trial. Charge
all library construction and validation costs, including unusable helpers, and
report amortization separately. Native online integration and a more general
retrieval mechanism remain required for a final algorithm claim.

The recovery requests are immutable and use the existing exact Astra route,
high reasoning, 8192 output-token cap and one-attempt provider contract. All
raw requests/responses and failed attempts are retained. Structure-valid helpers
are not evidence of successful recovery until executed and audited.

## Completed checkpoint results

All twelve generation slots produced structure-valid helpers. Their measured
construction cost is 150,189 input plus 13,781 output tokens (163,970 total;
38,144 cached input tokens are included in input). Both task-indexed library
replicates and the checkpoint-conditioned control were evaluated on all six
failed development scenes, with eighteen independently audited executions.

| Method | Valid successes / six checkpoints | Needle | Peg | BiPeg |
|---|---:|---:|---:|---:|
| Library replicate 0 | 4/6 | 1/1 | 3/3 | 0/2 |
| Library replicate 1 | 1/6 | 1/1 | 0/3 | 0/2 |
| Checkpoint-conditioned helpers | 4/6 | 1/1 | 3/3 | 0/2 |

No helper exceeded its action cap or raised an execution error. Recovering four
of six equals the simple four-step continuation and faster two-step continuation
diagnostics; no advantage over those controls has been established. The second
library generation also demonstrates synthesis variability. Do not select the
best library per scene or pool replicates as independent environments.

These checkpoints were chosen retrospectively from failed traces, so these
numbers measure conditional repair ability, not an autonomous monitor's task
success. All prefix replay, helper and suffix actions count. The fixed archived
suffix does not recompute targets after a changed state. Remaining requirements
are live detection/arbitration, compatibility with the actual continuing program,
and independently chosen test scenes.

A subsequent live-program diagnostic recovers both BiPeg failures with simple
flag-triggered continuation and short code blocks. It resumes actual Python,
which can recompute later handoff targets, whereas the earlier checkpoint
diagnostic fixes the archived suffix targets. Therefore the earlier 0/2 BiPeg
helper results do not establish that bounded continuation cannot solve those
scenes, nor that model-generated recovery is required. See the
[successor-aware checkpoint protocol](guarded-runtime-protocol-v1.md).
