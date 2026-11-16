# Inventory of matched source-checkpoint disturbances

The clean traces of direct regrasp and fixed progress contain **60 paired source
checkpoints** across six original programs and two scenes. Keeping both controller
positions produces 120 slots:

- **110 positions** have a subsequent physical action and a full three-step fault
  window inside the unchanged native horizon.
- **10 positions are unsupported**: eight checkpoints are no longer live and two
  lack room for the complete declared window. None is silently omitted.
- **54 checkpoint pairs** support both controllers. Two additional positions are
  supported on only one side. There are no coincident-schedule aliases.
- **Eight supported pairs reach the same source checkpoint at different physical
  clocks**, all in source-101 BiPegTransfer across the two scenes.

For that program, source-move checkpoints 2/3/4/5 occur at steps **26/34/38/44**
under direct regrasp and **24/26/30/36** under fixed progress, for both scenes.
Source statement identity is matched; physical state, remaining budget and the
next requested action are recorded separately and need not match.

The inventory selects all source-move checkpoints using clean trajectories only.
It does not filter on holding, observed disturbance sensitivity or successful
recovery. The original development data are already exposed. This is a schedule
inventory, **not a new recovery success result**, and consumes **zero native
episodes and zero model calls**. Any later fault execution must preserve the
controller's own clean prefix through its checkpoint, retain unsupported slots
and account for every unique physical schedule. Reserved final scenes are unused.

Four tests cover source-boundary validity, shared-clock coverage, unsupported
positions, horizon limits and duplicate schedule accounting.

[Inventory and bound inputs](inventory.json) /
[Planning protocol](../../docs/recovery-checkpoint-fault-inventory-v1.md) /
[Existing fixed-progress mechanism evidence](../recovery-motion-progress-control-v1-20261116/README.md)
