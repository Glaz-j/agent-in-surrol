# Canonical binding interface passes native parity; comparator correction retained

All **18 native executions** are valid. The complete audit verifies both
required physical/query parity controls, all actual binding writes, native
source reconstruction, injection evidence and cost settlements.

| Fixed interface policy | Successes / 6 | Steps | State queries |
|---|---:|---:|---:|
| No edit | 3 | 235 | 105 |
| Partial rule with stored-observation guard | 6 | 223 | 104 |
| Same guarded rule, refreshing x/y only | 6 | 223 | 104 |

No-edit and guarded-partial executions exactly match the earlier corresponding
online controls in actions, semantic queries, final states and task outcomes.
The coordinate arm verifies real mixed old/fresh writes; matching aggregate
cost and success does not establish an improvement over fixed partial updating.
It becomes another fixed comparator for subsequent generated policies.

## A comparator discrepancy invisible to physical parity

The ported partial body additionally requires a stored observation-root
dependency. This excludes the directly queried `robo.state().place_point` in
clean PegTransfer. On the two paired seed-1802/1803 training inputs, the original
rule refreshes that binding while this body keeps it. Its numerical value is
unchanged, so physical/query parity passes despite different selected masks.
This is a baseline-port discrepancy, not evidence of a learned policy advantage.

The published audit's `preflight_passed` field covers its frozen physical/query
parity and write-contract requirements; it does **not** prove exact equality of
the original selection rule. Before model synthesis, the
[six-case correction](../../docs/recovery-binding-policy-baseline-revision-v2.md)
adds an exact source-mask check and removes the extra dependency-list condition.
This run and all its costs remain intact. No existing evidence is rewritten.

Cost: **18 attempts, 681 physical steps, 313 state queries, zero model calls,
zero invalid executions**. Source programs and all six scenes were already
exposed. No generated method or new-source transfer was evaluated.

[Complete audit](final-audit.json) ·
[Raw evidence](../../runs/recovery-binding-policy-preflight-v1-20261116) ·
[Frozen protocol](../../docs/recovery-binding-policy-interface-v1.md)
