# Reference-controller attenuation calibration

Sixty development executions; zero model requests. This is a feasibility check, not an agent ranking.

| Task | Clean | Gain 0.75 | Gain 0.5 |
|---|---:|---:|---:|
| NeedleReach | 2/2 | 2/2 | 2/2 |
| NeedlePick | 2/2 | 2/2 | 2/2 |
| GauzeRetrieve | 2/2 | 2/2 | 2/2 |
| PegTransfer | 2/2 | 2/2 | 2/2 |
| NeedleRegrasp | 2/2 | 2/2 | 2/2 |
| BiPegTransfer | 2/2 | 2/2 | 2/2 |
| ECMReach | 2/2 | 1/2 | 1/2 |
| MisOrient | 2/2 | 2/2 | 2/2 |
| StaticTrack | 2/2 | 2/2 | 2/2 |
| ActiveTrack | 2/2 | 2/2 | 2/2 |

Selected global gain: **0.5**.

The auditor verified initial-state pairing, native environment verdicts, every requested/applied action transformation, intervention exposure and the preregistered selection rule. All reference failures remain in the table.

The selected condition, if any, demonstrates feasibility only on the two development seeds per task. It is not a guarantee for every formal scene. No formal agent result was used in the selection.

Raw receipts, actions, final states and process outcomes are in `evidence.tar.gz`; hashes and the complete recomputed selection are in `archive.json` and `audit.json`.
