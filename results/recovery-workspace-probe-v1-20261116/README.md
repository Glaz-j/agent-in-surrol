# Observed workspace clipping in the failed dual-arm regrasp

Both predeclared native replays passed the [complete audit](final-audit.json).
The added observer preserved the historical initial scene and observation,
every requested/applied action, the complete public trace excluding wall time,
the final state, completion result, physical steps and public query count.
All 87 steps and 174 arm commands have bound host-only observations.

| Exact historical case | Success | Steps | Queries | Clipped arm commands |
|---|---:|---:|---:|---:|
| source-100 BiPegTransfer, snapshot, clean | Yes | 37 | 28 | 0 |
| source-100 BiPegTransfer, snapshot, fault | No | 50 | 30 | 3 |

Both use the unchanged compiled `xy_regrasp` program from the completed
64-attempt study, seed 4100 and the same step 22–24 gripper-command fault.
The two cases were selected after seeing their outcomes. They are diagnostic
replays, not independent scenes, new efficacy results or a new algorithm.
New cost: **two attempts, 87 physical steps, 58 public queries, zero model calls**.
No retries or unknown costs. The protocol and exact program were published
before execution in commit `c1b43f85a7ed74be10ffe77cddffe0125e4790b2`.

## What was actually clipped

All three clipped commands occur on arm 1 in public call 18, the first
recovery's descent from step 27 to 30. Native SurRoL clips the EEF translation
command's world y coordinate to 0.02. The observer independently calculates
the command and captures the actual pose passed to `psm.move`.

| Native step | Unclipped EEF command y, world units | Accepted EEF command y, world units | Removed y command, physical mm |
|---|---:|---:|---:|
| 27 | 0.04239005 | 0.02000000 | 4.47801 |
| 28 | 0.04237920 | 0.02000000 | 4.47584 |
| 29 | 0.04233131 | 0.02000000 | 4.46626 |

The public tip target is `[2.85106, 0.04239, 3.50221]` in world units.
The final recorded tip-to-target distance is **4.25930 mm**, versus the
0.5 mm position tolerance. The call returns `reached=false`; its angle also
remains unconverged, with 0.61926 rad error. The fixed body then returns before
closing the jaw. The first recovery ends at step 30 with 20 native steps left;
the later endpoint continuation ends at step 41 with nine steps left. Neither
shows a holding gain at public call boundaries.

This establishes clipping of these actual EEF commands. EEF and tip poses are
recorded separately: an EEF limit is not a proof of universal tip
unreachability. The replay does not isolate clipping as the sole cause,
establish that a longer descent would succeed, or show that a different arm,
orientation or object realignment would fail. No simulator limit was changed.

## Research decision

The missing-translation explanation has already been rejected by the
[historical feedback audit](../recovery-feedback-geometry-audit-v1-20261116/README.md).
This replay instead identifies an executed-command constraint in the failed
repair. Do not justify another unconstrained synthesis round by missing drift,
or claim that another tolerance adjustment solves this failure. A subsequent
mechanism experiment must test a concrete alternative physical recovery and
its full-task continuation, retaining the fixed regrasp and equal-budget
controls. Workspace diagnostics remain private audit data, not extra policy
inputs. Automatic synthesis, applicability learning, independent search
stability and cross-program transfer remain unproven.

Implementation: `scripts/run_recovery_workspace_probe.py`, the small
`repro/recovery_workspace_probe` package and
`docs/recovery-workspace-probe-v1.md`. The existing native worker, fault,
controller, execution auditor and budget ledger were unchanged. Three focused
observer tests passed; full native parity is verified separately above.
