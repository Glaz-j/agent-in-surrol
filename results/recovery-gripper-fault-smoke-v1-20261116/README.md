# Gripper command fault qualified on three paired native programs

All **six attempts** passed the [complete interface audit](final-audit.json).
Each disabled-fault control exactly reproduces the published original replay's
initial state, complete actions, semantic primitive ledger, final state, success,
physical steps and query count. Clean/fault prefixes and the first fault-step
requested action match. Only the declared gripper action component is overridden;
all recorded task goals are unchanged. No model was called and no attempt retried.

| Source-100 task, scene 4100 | Clean success / steps | Fault success / steps | Changed jaw commands | Observed holding-loss steps |
|---|---|---|---:|---|
| NeedlePick | Yes / 32 | No / 32 | 3 | None |
| PegTransfer | Yes / 34 | No / 39 | 3 | None |
| BiPegTransfer | Yes / 37 | No / 44 | 1 | 22 |

All fault windows reached physical clocks 22, 23 and 24. Single-arm faults
target arm 0; BiPegTransfer targets donor arm 1. The dual-arm controller already
requests an open jaw in two window steps, so only one command actually changes.

The single-arm records do not contain a holding-to-not-holding transition during
the fault: the programs are affected before rigid grasp attachment is established.
BiPegTransfer does show an attachment loss. Thus these data demonstrate bounded
gripper command failures, not three instances of natural object slip. Native
physics handles release and contact; no host constraint or object-position edit
is made. The exact native source and 50-step horizon remain unchanged.

This establishes a useful diagnostic cohort: three successful original programs
become unsuccessful under the independently specified command fault. It is an
exposed three-task development sample, not a benchmark or evidence that a new
recovery algorithm works. The next [fixed-control experiment](../../docs/recovery-gripper-fault-controls-v1.md)
tests the existing endpoint continuation and fixed xy controls before a new
multi-step recovery synthesis round.

New cost: **6 attempts, 218 physical steps, 38 public queries, zero model calls**.
Previous generation and replay costs are additional. [Frozen protocol](../../docs/recovery-gripper-fault-smoke-v1.md)
and [all raw evidence](../../runs/recovery-gripper-fault-smoke-v1-20261116).
