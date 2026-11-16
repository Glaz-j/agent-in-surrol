# Service-boundary interpretation: source-level follow-up

Review date: 2026-11-17. This follow-up explains a limitation of the existing
received-block audit. It does not expand that audit's 42-episode denominator,
add model requests, alter the proxy, or replace any trial.

## Verified source and binary identity

The local CLIProxyAPI source checkout is at commit
`0db19025571684b198a2ef508f99b41c717337e8` (v8.0.38). The three source files below
have no local Git differences. The executable path of the live Windows proxy
process resolves to the installed core; its disk SHA-256 is
`9a97f1338c11502ba7ccf6f8643f1ae88a4398bc436fe0551a522c3d9c3cc48d`, matching
the [previous service probe](../evaluation-effort-probe-v1-20261117/findings.md)
and [binary/source correspondence review](../reasoning-capability-probe-v1-20261116/report.md).
This read-only check does not independently attest the process memory image or
every upstream routing decision.

| Source file under the pinned repository | SHA-256 of inspected bytes |
|---|---|
| `internal/translator/codex/openai/chat-completions/codex_openai_response.go` | `c98ed95819fd98af7158e10ecd31120423277a1b548e2491d146c6a85c736f4c` |
| `internal/runtime/executor/codex_executor_execute.go` | `8a1eb996a1eabd2cd995c825589d1385ffe3300a5c41008072ea415a29e5eb20` |
| `internal/runtime/executor/codex_executor_terminal.go` | `ac59a09faf8fdd50e1a4450dbcf19af64c01dbb73bded88e6be49e74d4d3fcab` |

## What the conversion does

The pinned [non-stream response converter](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/translator/codex/openai/chat-completions/codex_openai_response.go#L474)
iterates the upstream response output array. For each message item, its
`output_text` parts are appended to one content string, without preserving
message boundaries or selecting a message phase. Reasoning items go to a
separate reasoning-content field. The relevant message branch starts at
[line 572](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/translator/codex/openai/chat-completions/codex_openai_response.go#L572).

Consequently, two upstream message items that each contain the same executable
block would yield two adjacent blocks in the downstream content string. This
is an implication of the source, not a reconstructed upstream event from the
robot trials. One upstream message already containing two blocks could produce
the same downstream text. The archived chat-completion payload cannot
distinguish those possibilities.

The [non-stream executor](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/runtime/executor/codex_executor_execute.go#L145)
collects completed output items and calls the response converter after a terminal
event. The [output reconstruction helper](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/runtime/executor/codex_executor_terminal.go#L92)
retains a nonempty terminal output array, with ID hydration where needed.
When that array is absent or empty, it reconstructs it from collected indexed
and fallback items. Without an upstream event trace, this review cannot establish
which branch was taken in any particular failed robot episode.

## Evidence boundary and reporting consequence

At inspection, the on-disk configuration explicitly set `request-log=false`,
`logging-to-file=false`, and `debug=false`. No request-log directory was present
in the inspected core directory. These observations do not prove every historical
logging state or exclude logs stored elsewhere; the experiment archive contains
client-side payloads, not the corresponding upstream event streams. No logging
setting was changed for this review.

The supported finding remains that executable blocks were repeated in the
received service response and were executed in that order. The local block
audit rules out extra local execution duplication for its inspected episodes.
It does not establish a model-only defect, a proxy-only defect, or that removing
duplicates would have made a task succeed. Successful episodes with repeated
blocks remain in the audit as counterexamples to a blanket failure rule.

The evaluation compares retained agent interfaces through the disclosed common
service route. Its interpretation must include this transport behavior; it
does not isolate an abstract framework's performance from its message protocol.
Changing message handling would define a new implementation and requires a
separate versioned comparison, not retrospective replacement of these attempts.
