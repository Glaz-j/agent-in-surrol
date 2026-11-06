# Repair v3: complete first generation round

This immutable checkpoint contains all 15 round-0 candidates across three
tasks and five methods. It is **not the final 30-candidate comparison**.
The live campaign continues under its unchanged frozen protocol.

| Task | Method | Parent on selected cases | Candidate | Gate |
|---|---|---:|---:|---|
| BiPegTransfer | B2 | 6/7 | 5/7 | rejected |
| BiPegTransfer | B3 | 6/7 | 5/7 | rejected |
| BiPegTransfer | B4 | 6/7 | 5/7 | rejected |
| BiPegTransfer | C1 | 6/7 | 6/7 | rejected |
| BiPegTransfer | A1 | 6/7 | 6/7 | rejected |
| NeedleRegrasp | B3 | 7/7 | 5/7 | rejected |
| NeedleRegrasp | B4 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | C1 | 7/7 | 5/7 | rejected |
| NeedleRegrasp | A1 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | B2 | 7/7 | 3/7 | rejected |
| PegTransfer | B4 | 6/7 | 7/7 | accepted |
| PegTransfer | C1 | 4/7 | 7/7 | accepted |
| PegTransfer | A1 | 4/7 | 7/7 | accepted |
| PegTransfer | B2 | 6/7 | 7/7 | accepted |
| PegTransfer | B3 | 6/7 | 7/7 | accepted |

Acceptance requires preserving the designated regression cases, a strict net
gain and at least one repaired failure on the selected seven cases. These are
search and selection outcomes. They do not establish full-bank effectiveness,
an advantage over another method, held-out generalization or algorithmic novelty.
Different methods may select different scenes, so selected scores are not paired
method comparisons.

All 15 generation records passed independent model/usage verification: **256,412
tokens**. The **105** new physical evaluations used **3,447 simulator steps**;
all passed the raw evidence audit and made zero evaluation model/network calls.
Source generation, the prior three failure confirmations and the stopped-v2
55,530-token cost remain separately accounted, never silently discarded.

All 120 original bootstrap records and the three prior failure confirmations
were rechecked. No final-development slot is present in this archive. Final
success rates and whole-campaign costs remain unknown. Expected missing later
records in the [machine report](report.json) are not new policy failures.

Raw evidence commit: `86fe78b8e4441d7e1662ba00608c8ac4c80c2cfd`. [Archive verification](archive-verification.json)
uses only that Git archive and its reporter/auditor; no simulator or HTTP module
was imported. Later live workspace results were excluded.
