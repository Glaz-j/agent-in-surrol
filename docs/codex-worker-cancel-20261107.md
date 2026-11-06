# Windows worker cancellation through WSL: one fake SSE case

The independent Codex bridge passed one **caller-disconnect-after-first-SSE**
check on this computer. A real Windows Python worker was alive before the
client disconnected and its Windows process handle was signaled before any
harness termination. This validates this cancellation path on the tested
Windows/WSL configuration, not every interop failure mode.

The machine-readable evidence is
[codex-worker-cancel-20261107.json](../results/environment/codex-worker-cancel-20261107.json),
schema `pyrua-surrol-codex-windows-cancel-proof-v1`, top-level `passed=true`.
Its raw SHA256 is
`ef34b27ac3de4d4dc5cc287dbe87a71cef188284ef07081ec7bcf83cf948e7a6`.
The unchanged tested bridge,
`scripts/codex_proxy_bridge.py`, has SHA256
`7e8c0a1057b150cf8f0d8beca5a55ec35edbbc1e5f111687e9010c5681a1fa9c`.

## Isolation and ownership

Only a new fake configuration/token and a one-request Windows loopback HTTP
server were used. The fake server sent one SSE event, then waited at most
40 seconds. It has no forwarding path. The WSL listener used port 0 (an isolated
OS-assigned port), a private temporary token/audit directory, and a 45-second
request deadline. Neither existing ports 18317/18318 services nor production
configuration/credentials were accessed or changed. No real provider request,
model, robot or simulator was invoked.

Windows auxiliary processes were launched hidden; the observed worker and
helpers had `MainWindowHandle=0`. The controller used the unchanged bridge's real
WSL-to-Windows Python invocation, not a Linux fake worker.

The valid case nonce is `71d02207046e4c9f9cdcd2e4b345f4b9`. Exactly one Windows
Python command matched this nonce and `--worker-config`; its executable and
exact fake-config path were checked. Ownership records preserve PID, creation
time, executable, command line and command-line hash. A Windows
`OpenProcess` handle was acquired and verified alive **before** authorizing
the client to disconnect. Keeping that handle avoids confusing PID reuse with
termination.

## Observed lifecycle

All times below are UTC on 2026-11-06 (local date 2026-11-07).

| Event | Evidence |
|---|---|
| Real Windows worker | PID 34836; created at 21:36:29.2302420Z; `E:\anaconda3\python.exe` |
| Upstream request | `POST /v1/responses?diagnostic=71d02207046e4c9f9cdcd2e4b345f4b9`, Windows loopback port 62411; generated fake authorization matched |
| Caller receives first event | 21:36:29.457877Z; HTTP200 and unique nonce verified |
| Caller closes socket | 21:36:30.323427Z |
| Windows process-handle observation | 21:36:30.364902Z; `WAIT_OBJECT_0`, before any harness worker kill |
| Bridge audit | `caller_disconnected`; `capture_complete=false`; 85 response bytes recorded |
| Fake upstream | peer reset after 0.89s, far below its 40s hold bound |
| Harness | no fallback cleanup action; outer process completed in 3.426399s under the 90s bound |

The worker had already exited when the Windows wait began, so its measured wait
was 0s. **This does not mean zero termination latency.** The timestamp difference
from the disconnect marker to observation is approximately 41.475ms; the tested
requirement was exit within 10s after receipt of that marker.

The bridge's audit `worker_pid=44411` and exit code−15 refer to the **Linux
interop process**. The independently observed Windows PID is 34836. The Windows
handle check, rather than that Linux exit code alone, is the new evidence.

After completion, Windows owned PIDs 34836/12552/4404 and Linux owned
PIDs 44408/44409 were absent. Listener SIGTERM was used only for ordinary harness
cleanup after the worker-exit observation; this was not an in-flight
listener-shutdown test.

## Excluded preliminary attempt

The earlier nonce `f40626667f244e24aae099d1ae06a1dd` is preserved as
`harness_aborted_before_disconnect_test`, `passed=false`. An optional
`Get-NetTCPConnection` provenance query exceeded its 4s timeout before the
disconnect test was authorized. Windows worker PID 17508 was then stopped only
after rechecking its exact creation time, executable and nonce-bearing
fake-config command. This was **harness fallback termination**, not successful
bridge cancellation. Its bridge audit correctly says `worker_error` and
`capture_complete=false`.

The initial runner exited after 8.38s; its already-started controller later
completed cleanup within the 90s total bound. A late controller-local
`test_completed` flag is explicitly not a valid verdict for this aborted
attempt. All its owned Windows/Linux PIDs were subsequently confirmed absent.
The nonessential TCP cmdlet was removed from the isolated harness; the valid
case instead used unique nonce/config ownership, the received fake SSE event,
and a live Windows process handle. No bridge code changed and no further
cancellation tests were run.

## Reproducibility and limits

The JSON embeds the observed lifecycle records, exact Windows ownership
metadata, both bridge audit terminal records, outer watchdog results, and raw
file/source hashes. Full local harness/raw artifacts are under
`_internal/diagnostics/codex-worker-cancel-20261107/<nonce>/`; they remain ignored.
They contain fake inputs only. Reproduction must use a fresh nonce directory,
fake token/config, dynamically allocated ports and hidden auxiliary processes;
never reuse production credentials or kill a PID without creation-time and
exact-command ownership checks.

This result does not test a real provider, Codex model behavior, compact,
WebSockets, cancellation during every HTTP phase, or SIGTERM of a listener
with an in-flight Windows worker. Those claims remain outside this evidence.
