# Native Codex/MCP SurRoL preflight: one completed development case

The registered NeedleReach seed 0 attempt completed successfully through the real
SurRoL host/backend, unchanged PyRUA Codex runtime, ArmToolkit and MCP server.
The backend reported success after **9 environment steps**. This verifies one
bounded integration path; it is not the paper's original 700-instance experiment,
a full benchmark, or a success-rate comparison with the earlier OpenAI-runtime runs.
This development scene was already known before the attempt.

The run followed the [registered contract](native-codex-surrol-preflight-plan-20261107.md).
Its frozen plan identity is
`0a65ba674ad736f5033803225a1dc66b05ee2ce298d077f4ec4cd3b9e6e22506`.
It used author Codex CLI 0.155.1, the full pinned fallback catalog, the existing
SurRoL plugin and stable environment, requested `gpt-6-astra` with `high` reasoning,
and retained pure feedback, on-demand images and the native 50-step horizon.
No scenario or model retry was performed.

## What actually happened

| Measure | Observed value |
|---|---:|
| Planner starts / native outer turns | 1 / 1 |
| Responses HTTP requests / complete responses | 3 / 3 |
| Executed MCP calls | 1 Python cell + 1 finish |
| Backend primitive calls | 2 state queries + 2 moves |
| Steps used by the moves | 6 + 3 = 9 |
| Backend result | `completed`, `environment_success=true` |
| Policy / native total / Windows owner wall time | 16.86 / 20.25 / 34.86 s |

Three HTTP requests are not three native outer turns. The first response supplied
the Python cell, the second supplied `finish`, and the third supplied final text.
Wire arguments, the saved cell, native MCP events and subsequent verbatim tool
feedback agree. The model read the live initial public state, moved above the
goal and approached it. The final public state reports step 9, success and
termination. Its terminal distance is approximately 3.085 mm, within the native
5 mm predicate. The terminal move has `reached=false`; that flag and the model's
success summary do not replace the backend's task predicate.

All three requests and responses were byte-identical between the guard and the
private bridge capture. Each complete HTTP entity reached EOF and passed
validation before release to Codex. The first recorded primitive occurred about
18 ms after the first release. Allowlisted headers were preserved, with the
declared `Accept-Encoding: identity` transformation. Full buffering changes
streaming latency and remains a disclosed transport condition.

Only native `python` and `finish` were called. The four unavoidable auxiliary
schemas were advertised but unused. Native MCP advertised tools, no resources
capability; resource and template listing returned `-32601`.

## Provider-reported usage and context

The provider reported **49,775 total tokens**: 49,468 input, including 32,512
cached input, and 307 output. Reported reasoning output was 0 despite the `high`
request setting. Cached tokens are a subset of input; reasoning tokens are a
subset of output, not extra totals. Native cumulative usage matches the sum of
the three provider responses. Model identifiers are provider declarations, not
proof of the internal serving engine. No dollar price is inferred.

The complete native prompt was sent unchanged. Fresh Codex also inserted its
five built-in system-skill summaries (`imagegen`, `openai-docs`, `plugin-creator`,
`skill-creator`, `skill-installer`), permission instructions and environment
context. These are visible in the published first request. This was not
native-prompt-only input; no old experiment rollouts, guides or task memories
were copied into the fresh home.

Codex appended only a `trust_level = "trusted"` section for this episode's
workspace to the fresh configuration. The startup configuration hash is
`87eb8545aa65b5e9c56bd08b64b895ee50d147cebfc048e27840b7083853c57f`;
the final original file hash is
`341308cc827d1560c3aaee9af0e6d3313e882497fdeb82e496953a6bcd35b4ae`.
The public startup file is explicitly named **derived**: it is reconstructed
from the frozen template and recorded guard port and matches the launch binding.
No separate original startup file was retained. All earlier configuration bytes
remain unchanged in the final file.

## Cleanup and preserved diagnostics

The owned cgroup enforced 1.5 GiB memory, no swap and 128 tasks. The sampled
memory peak was 350,683,136 bytes. Both host memory thresholds remained above
their stop levels. Cleanup records and the subsequent independent observation
found no owned Linux identities, no matching Windows workers, and all three
owned listeners closed. No Windows fallback termination was needed.

Two diagnostics are retained. The observation thread recorded only
`FileNotFoundError`, without path or errno; a disappearing `/proc` entry is a
plausible explanation, not an established cause. Complete CLI identity and MCP
capability records nevertheless exist. Final `systemctl stop` returned 5 because
the transient unit was already unloaded; the independent PID, cgroup and port
evidence establishes cleanup. Neither diagnostic caused another attempt.

## Public verification boundary

The [attempt-01 evidence package](../results/environment/native-codex-surrol-preflight-20261107/attempt-01/README.md)
contains original guard request/response bytes, native episode artifacts, the
final configuration, key source snapshots and ownership/cleanup evidence. Its
[index](../results/environment/native-codex-surrol-preflight-20261107/attempt-01/index.json)
binds every package file except the index itself. Raw bytes are preserved using
package-local Git attributes.

From the repository root, run:

```sh
python results/environment/native-codex-surrol-preflight-20261107/attempt-01/verify_public.py
```

This standard-library-only verifier reads public files. It checks the index,
SSE completion/model/usage, actual tool payloads and feedback, saved code,
native ledger/outcome, prompt/configuration binding and recorded cleanup. It
does not start Codex, access the network, execute policy code or run a simulator.
It does not re-observe live processes or reproduce the entire private audit.

The original [independent audit report](../results/environment/native-codex-surrol-preflight-20261107/attempt-01/report.json)
passed 773 checks. Its unchanged helper is included as `source/audit_private.py`,
but requires the original private bridge records and source/environment files.
The bridge raw directory, credential file, private home/cache, Codex databases,
sessions and full resource samples remain outside Git. Public bridge hashes and
allowlist comparisons record the private comparison; their equality cannot be
independently recomputed without those private bytes. Resource extrema are
sampled observations, not guarantees about unsampled instants.

Publication preparation matched this run's local credential in memory against
the package, including bounded Unicode/backslash decoding and nested JSON
strings. Neither that value nor its hash is published. This check does not
establish absence of arbitrary unknown secrets; the repository owner separately
reviews the configured upstream credential before publication. The guard's
scanner does not protect the bridge's earlier private archive. Building and
verifying this package added **zero API requests and zero simulator steps**.
