# Three-level service diagnostic: interrupted and bounded continuation registered

This is the evaluation workplan's bounded service check, not a robot benchmark.
It reuses two already-exposed native-online request contexts: the first model
request and its observation-conditioned continuation. Only `reasoning_effort`
changes. There are two requests per context/level, 12 requests in total.

- First context order: low, medium, high, high, medium, low.
- Second context order: high, medium, low, low, medium, high.
- No robot action, new scene, or generated program is executed.
- No client retries; stop on the first provider/process failure and retain it.
- The outer per-request deadline is 180 seconds; HTTP operation timeout is 150.
- Proxy-side retries and the upstream hard output cap remain unverified.
- No cache flush or causal latency claim; preserve reported cache buckets.

The protocol pins request identities and local dependencies. The runner refuses
to start before the exact protocol and dependency bytes are committed and the
local HEAD matches origin/main. That is a reproducibility check, not a substitute
for observing the actual upstream model configuration.

HTTP acceptance alone is insufficient to conclude that low/medium/high are
distinct effective reasoning modes. Report request forwarding evidence, model
identity, usage completeness, and the distribution of reported reasoning/output
tokens separately. Even different outputs do not prove internal settings were
honored. The probe's small repeated sample cannot measure robot success or speed.

Prepared implementation:

- `scripts/probe_evaluation_effort.py`
- `scripts/audit_evaluation_effort_probe.py`
- `tests/test_evaluation_effort_probe.py`

The three offline tests pass: only the requested effort changes, an unpushed
protocol blocks dispatch, and a failed attempt stops without retry while keeping
unknown usage as null. These tests made no model requests.

After the preflight commit, the WSL compatible environment can execute the frozen
probe via `scripts/run_with_local_proxy.py`. Keep raw receipts under a new run
directory; independently audit completed receipts before publishing any finding.
Do not overwrite an interrupted attempt or silently complete it with a second run.

The first registered request failed with `ConnectError` before a response was
received. The runner stopped as specified. Both the Windows proxy and WSL bridge
were initially absent. After restoring them, the bridge exposed a missing
`WSLInterop` binary-format registration; Windows Python could not execute from
WSL. Restoring that runtime registration made the authenticated models endpoint
return HTTP 200 with `gpt-6-astra` listed. The proxy remains version 8.0.38.
The underlying interoperability failure is also documented in the
[Microsoft WSL issue tracker](https://github.com/microsoft/WSL/issues/41796).
No provider credentials or routing configuration were changed.

`continuation.json` retains and hashes the interrupted attempt, then authorizes
only the previously unsent indices 2–12. Index 1 is not retried or replaced.
The combined cap remains 12 client generation attempts. Initial-context low
therefore has at most one successful observation instead of two; this missingness
must remain visible in the report. The first attempt's usage remains unknown.

Final status: **1 failed client attempt, 11 completed requests,
0 new robot episodes**. [Findings](findings.md) and [audit](audit.json) retain all
12 attempts. `scripts/complete_evaluation_effort_probe.py` and its offline test
enforce no overwrite, no replacement, and stopping on another fault. Its audit
CLI currently requires an absolute `--out` run-directory path.

[evidence.tar.gz](evidence.tar.gz) retains both the original interruption and
the eleven-request continuation, 76 files, SHA-256
`a0316bf65f37cb714eb74acc38141640682465695683377fe401745c6f8dfe54`.
