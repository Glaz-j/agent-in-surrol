# Repair v3: complete search, final comparison pending

All 30 planned generations and 420 selected-case search records are closed.
The final 720-slot phase is excluded from this immutable snapshot and continues
in the live workspace. **No full-bank method score is claimed here.**

| Task | Method | Round | Incumbent on selected cases | Candidate | Gate |
|---|---|---:|---:|---:|---|
| BiPegTransfer | B2 | 0 | 6/7 | 5/7 | rejected |
| BiPegTransfer | B3 | 0 | 6/7 | 5/7 | rejected |
| BiPegTransfer | B4 | 0 | 6/7 | 5/7 | rejected |
| BiPegTransfer | C1 | 0 | 6/7 | 6/7 | rejected |
| BiPegTransfer | A1 | 0 | 6/7 | 6/7 | rejected |
| NeedleRegrasp | B3 | 0 | 7/7 | 5/7 | rejected |
| NeedleRegrasp | B4 | 0 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | C1 | 0 | 7/7 | 5/7 | rejected |
| NeedleRegrasp | A1 | 0 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | B2 | 0 | 7/7 | 3/7 | rejected |
| PegTransfer | B4 | 0 | 6/7 | 7/7 | accepted |
| PegTransfer | C1 | 0 | 4/7 | 7/7 | accepted |
| PegTransfer | A1 | 0 | 4/7 | 7/7 | accepted |
| PegTransfer | B2 | 0 | 6/7 | 7/7 | accepted |
| PegTransfer | B3 | 0 | 6/7 | 7/7 | accepted |
| BiPegTransfer | B3 | 1 | 6/7 | 6/7 | rejected |
| BiPegTransfer | B4 | 1 | 6/7 | 6/7 | rejected |
| BiPegTransfer | C1 | 1 | 6/7 | 6/7 | rejected |
| BiPegTransfer | A1 | 1 | 6/7 | 6/7 | rejected |
| BiPegTransfer | B2 | 1 | 6/7 | 6/7 | rejected |
| NeedleRegrasp | B4 | 1 | 7/7 | 3/7 | rejected |
| NeedleRegrasp | C1 | 1 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | A1 | 1 | 7/7 | 4/7 | rejected |
| NeedleRegrasp | B2 | 1 | 7/7 | 5/7 | rejected |
| NeedleRegrasp | B3 | 1 | 7/7 | 3/7 | rejected |
| PegTransfer | C1 | 1 | 6/7 | 6/7 | rejected |
| PegTransfer | A1 | 1 | 7/7 | 7/7 | rejected |
| PegTransfer | B2 | 1 | 7/7 | 7/7 | rejected |
| PegTransfer | B3 | 1 | 7/7 | 7/7 | rejected |
| PegTransfer | B4 | 1 | 7/7 | 7/7 | rejected |

Five candidates were accepted, all in PegTransfer round 0. Round 1 accepted
none. Each BiPegTransfer and NeedleRegrasp method retains its original P0;
each PegTransfer method retains its own round-0 accepted candidate. The frozen
finalist registry is included in the raw archive.

B2 always generates a fresh rewrite from P0 without execution feedback, but
its candidate is gated against that method's current incumbent on matched
selected cases. The table therefore reports incumbent gate scores, not a
claim that every candidate was generated from that incumbent.

Selection and the four designated regression cases differ across methods.
The gate preserves successful designated regression cases and requires a net
selected-case gain; it is not a guarantee over all 40 development cases.
Selected scores are not paired cross-method performance estimates.

**Generation cost: 507,516 provider-reported tokens in 30 HTTP attempts**,
including every rejected candidate. There are **223 new verified search
episodes and 7,366 new simulator steps**: 210 candidate evaluations plus 13
additional incumbent evaluations. All 120 original bootstrap records and
three failure confirmations were rechecked. Source generation, stopped-v2
55,530 tokens, and the three confirmations' 142 extra steps remain separate.

The [independent machine report](report.json) retains null final scores.
Expected missing final-slot diagnostics are not policy failures. Generation
usage is complete, while full final-phase simulation cost is not yet known.

Raw evidence commit: `78ba27d8dbdf269f63cd946ab6406fbe2b0085ac`. [Archive verification](archive-verification.json)
uses its own reporter and evidence auditor with external artifact reads
restricted to that archive; no simulator or HTTP module was imported.
No new model request or simulation was performed for this report.
