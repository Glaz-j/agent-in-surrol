# All six fresh native programs pass unchanged-source replay

All six planned original-program replays completed validly and successfully.
For every source, the initial scene and observation hashes, entire semantic
primitive-call ledger, physical step count and final environment success match
the corresponding native acquisition episode. Only wall-clock timestamps and
durations are removed from the call-ledger comparison.

| Source | Task | Success | Steps | Primitive-ledger parity |
|---|---|---:|---:|---|
| 100 | NeedlePick | Yes | 32 | Exact |
| 100 | PegTransfer | Yes | 34 | Exact |
| 100 | BiPegTransfer | Yes | 37 | Exact |
| 101 | NeedlePick | Yes | 31 | Exact |
| 101 | PegTransfer | Yes | 38 | Exact |
| 101 | BiPegTransfer | Yes | 42 | Exact |

New cost: **6 native attempts, 214 physical steps, 38 public state queries,
zero model calls**. Acquisition costs (32 HTTP calls, 398,572 reported tokens,
214 physical steps) are separate and additional. No attempt was replaced.

The original acquisition does not contain per-step physical action traces;
therefore this is exact primitive-ledger parity, not a measured low-level
action-trajectory parity claim. All six development sources were included,
including source 101 BiPegTransfer whose refresh slice is unsupported.

This qualifies the integration for subsequent recovery experiments. It does
not demonstrate recovery improvement, generalization to new scenes, or a learned
policy advantage. The new source dispatcher preserves original native source
checks rather than weakening an existing ten-task schema.

[Complete audit](final-audit.json) ·
[Frozen protocol](../../docs/recovery-fresh-source-replay-v1.md) ·
[Original replay records](../../runs/recovery-fresh-source-replay-v1-20261116)
