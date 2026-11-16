# Three-level service diagnostic: prepared, not executed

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

Status at preparation: **0 of 12 diagnostic requests, 0 new robot episodes**.
