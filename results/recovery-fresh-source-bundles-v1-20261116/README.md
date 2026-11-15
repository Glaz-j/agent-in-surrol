# Fresh source bundles and static repair-interface coverage

Source 100 contains the three native programs generated at scene seed 4100;
source 101 contains the three generated at seed 4101. The new bundle schema
preserves all assistant responses, original code hashes, source generation
costs and links to independently checked native evidence. Existing ten-task
source schemas and validators are unchanged.

| Source | Task | Static refresh-slice inventory |
|---|---|---|
| 100 | NeedlePick | Supported |
| 100 | PegTransfer | Supported |
| 100 | BiPegTransfer | Supported |
| 101 | NeedlePick | Supported |
| 101 | PegTransfer | Supported |
| 101 | BiPegTransfer | Rejected: observation-dependent refresh recipe at statement 22 |

Coverage is **5/6 at the static slice/context level**. This is not complete
candidate compilation, successful native execution or recovery benefit. All
six remain in source-integration replay and coverage denominators. No source
code was modified to fit the interface.

The structural code hash includes identifiers and constants; it is not a proof
of semantic diversity or invariance under renaming. The separately frozen
replay protocol checks each original program on its original scene before
recovery trials.

[Sealed inventory](inventory.json) · [Source 100](source-100.json) ·
[Source 101](source-101.json) ·
[Replay qualification protocol](../../docs/recovery-fresh-source-replay-v1.md)
