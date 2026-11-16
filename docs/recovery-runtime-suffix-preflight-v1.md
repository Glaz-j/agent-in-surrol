# Runtime continuation metadata: native parity preflight

## Purpose

Earlier generated local repairs see current geometry, attachment and remaining
budget, but not an explicit runtime representation of the remaining source.
Offline access to full Python does not demonstrate continuation-conditioned
execution. This extension exposes a conservative, read-only sequence of future
robot operations to the local monitor and repair function as `continuation`.
This preflight establishes interface fidelity, not recovery efficacy or novelty.

The descriptor is `(complete, operations)`. Each operation is
`(opcode, arm, jaw0, jaw1, declared_cap, conditional_not_done)`:

- Opcode 0 is state observation, 1 single-arm move, 2 simultaneous-arm move,
  and 3 gripper command. State observations have no physical cap.
- Arm is literal 0/1, -1 for both arms, or None when dynamic.
- A jaw value is 1 for literal positive/open, -1 for literal nonpositive/close,
  or None when unavailable/dynamic. The nonpositive category is a source sign,
  not proof of attachment. Both-arm calls retain both signs.
- Cap is a positive literal source cap, a known API default, or None. It is
  neither a predicted duration nor a lower bound on continuation cost. A
  simultaneous-arm cap describes one shared physical clock.
- Conditional marks operations inside the exact `if not robo.done` guard.
  Unknown branches/helpers stop extraction and set completeness false; they
  are never treated as an empty completed suffix.

No future coordinates, source variable names, task names, source IDs, scene
seeds, fault times, evaluator labels or absolute execution clock enter this
descriptor. Numeric step caps and operation order are legitimate program
semantics. Renamed variables and changed world coordinates leave descriptors
unchanged. Simple numeric assignments, copies and coordinate updates can be
traversed without evaluating them; dynamic argument values remain unknown.

## Compiler and masking control

Require one unconditional source move and no second robot call in the same
annotated statement. Preserve every original source cell and action expression.
Only existing API wrapping and a literal continuation keyword are added.
The monitor and repair gain one formal argument. The native monitor log records
the exact descriptor passed at each source-move boundary. Header restoration
checks preserve the original cache, observation, intervention-count and budget
scaffolding after removing only these additions and replaceable function bodies.

The masked variant always supplies `(False, ())`, explicitly unknown, while
retaining the same scaffold. In this preflight **both variants keep the unchanged
fixed regrasp body and predicate**, which ignore the new argument. Both use the
complete fixed-progress host wrapper, including paid probes and repeat
suppression. Future generation may use the argument; no generated policy is
tested or admitted here. This tuple representation does not grant source-variable
writes, control-flow jumps or access to future evaluated targets.

## Prospective schedule

Use every one of the six qualified source programs, scene seed 52000, and both
clean and fault14 conditions from the existing full-progress grid. Run these
12 cases with context and with masked context: **24 new native attempts**, zero
model calls and no retries. These are three physical task/scene clusters; the
selection is an interface check across every source and normal/fault execution,
not a generalization or efficacy benchmark. Seed 52001 and all final reserved
evaluation seeds are not newly executed by this preflight.

Preparation requires the completed full-progress proof, its raw files, and
successful native compilation of all twelve source/variant applications. Freeze
and publish the protocol, manifest and code before execution. Failed attempts
and unknown costs remain accounted; no in-place reruns or edits of frozen code.

## Required checks

For every attempted episode require valid native execution, identical initial
scene/observation hashes, all physical actions, final states, whole-episode
outcomes, physical/query costs and semantic public API traces relative to its
completed full-progress counterpart. The progress-wrapper journal must match
exactly and replay all paid decisions. Native monitor events must match the
reference after removing the new continuation field; that field must equal the
declared context (or explicit mask) at each visited source site.

Only all-24 parity admits this interface for a separate synthesis study. It does
not show that continuation metadata helps. The later study must compare the
same generated recovery with/without this input, generated/fixed applicability,
strong fixed controls and matched-budget search, and validate on new programs.

Use `scripts/run_runtime_suffix_preflight.py --out RUN_DIR` with `--prepare`,
`--run`, or `--audit REPORT_PATH`.
