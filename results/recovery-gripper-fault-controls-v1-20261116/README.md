# Endpoint continuation and xy refresh do not repair the command faults

All **12 new attempts** passed the [complete comparison audit](final-audit.json),
including original-source/application provenance, native actions, binding
decisions/writes, fault events, unchanged goals and paired pre-fault prefixes.
No attempt was replaced. The original six qualification attempts are reused
and remain additional cost.

| Controller | Clean successes | Fault successes | Total successes | Steps, all six | Public queries, all six |
|---|---:|---:|---:|---:|---:|
| Original source (prior qualification) | 3/3 | 0/3 | 3/6 | 218 | 38 |
| Simple endpoint continuation | 3/3 | 0/3 | 3/6 | 223 | 104 |
| Endpoint continuation + fixed xy | 3/3 | 0/3 | 3/6 | 223 | 104 |

The two recovery controls also have byte-identical complete `actions.json`
records for each of the six matched cases. Updating xy supplies no additional
physical behavior here. The aggregate cost columns charge failed episodes;
they are not a paired-success efficiency comparison.

The [endpoint diagnostic](endpoint-diagnostic.json) verifies these action pairs
and exposes the monitor limitation. Both single-arm fault cases have two
closed-jaw endpoints above an unattached object, yet invoke zero endpoint
repairs. BiPegTransfer invokes one five-step endpoint repair and still fails.
All clean cases have zero such elevated missing-attachment endpoints and zero
repair invocations. Tool-tip arrival does not establish successful object grasp.

This is a different failure boundary from the previous horizontal-displacement
study: updating positions and finishing an unfinished tool motion do not restore
grasp acquisition/transfer in these three exposed source-program cases. The
single-arm fault records are not mislabeled as loss of an already established
attachment. Normal cases remain successful under both controls.

The [prospective regrasp comparison](../../docs/recovery-grasp-repair-pilot-v1.md)
keeps the source and binding scaffolds and changes only endpoint applicability
and the physical repair body. It supplies a strong hand-written multi-step
control before any learned-body claim. Its [v1 implementation rejection](../recovery-grasp-repair-pilot-v1-20261116/README.md)
is retained and a [separate API-valid revision](../../docs/recovery-grasp-repair-pilot-v2.md)
has been specified. Three tasks from one generation seed do
not establish cross-source transfer or independent search stability.

New cost: **12 attempts, 446 physical steps, 208 public queries, zero model
calls and zero unknown action/query costs**. [Protocol](../../docs/recovery-gripper-fault-controls-v1.md)
and [raw evidence](../../runs/recovery-gripper-fault-controls-v1-20261116).
