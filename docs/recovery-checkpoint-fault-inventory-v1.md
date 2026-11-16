# Inventory for source-checkpoint-aligned disturbances

Two of the fixed progress controller's three gains on the exposed development
grid involve different commands at the same absolute disturbance time. Before
claiming recovery at a matched execution phase, enumerate every source-move
checkpoint on each comparator's own audited clean trajectory.

The comparators are unchanged direct regrasp and the fixed progress wrapper.
Use all six original source programs and both scene seeds 52000/52001. A phase
is the source statement containing an unconditional move_to call, identified by
the existing static context extractor and sequential MONITOR_EVENT index. The
anchor is the physical clock immediately after that source move, before its
optional local recovery. No new source instrumentation or runtime is introduced.

For each source/scene/phase/controller position, plan the same three-step jaw-open
override on the existing fault arm, starting at that controller's clean anchor.
The source statement must match across controllers, while physical clock,
remaining budget, state and next action may differ. Those differences are
recorded explicitly. This aligns source checkpoints, not exact physical states
or unobserved semantic task stages. Calibration uses clean trajectories only;
the development cohort and previous disturbance outcomes are already exposed.

Keep every static source checkpoint in the inventory. Mark unvisited/non-live
checkpoints, missing subsequent physical actions and windows outside the native
horizon unsupported with reasons. Do not select only checkpoints with holding
or observed fault sensitivity. No step cap is extended. If zero-step operations
create coincident schedules, retain their phase labels but identify one physical
schedule representative; they must not count as independent repetitions.

This stage reads existing evidence and executes zero robot episodes and zero
model requests. Every used clean artifact must match the complete native audit,
and source preservation must bind it to the original program. Tests cover alias
handling, unsupported positions, native-horizon limits and fabricated mid-call
anchors. No perturbation effectiveness follows from this inventory.

Before a later execution study, freeze its full schedule, native budgets and
audit rules. Each executed fault case must reproduce its own clean action prefix
through the anchor and the first requested action, and its source checkpoint
identity must agree. Report all source-phase positions, supported paired phases,
unique physical schedules, inactive/changed fault commands, physical holding
transitions, final task completion and full costs separately. Inherited exact
schedule matches may be reused only with explicit native proof and provenance;
they must not be counted as new attempts. Reserved final scenes remain untouched.
