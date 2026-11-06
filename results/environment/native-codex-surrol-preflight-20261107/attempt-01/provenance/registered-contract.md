# Native Codex/MCP SurRoL integration preflight — registered contract

This contract specifies one future technical attempt, not an executed result.
The final implementation and source/configuration/binary hashes must be frozen
in its machine-readable plan and pushed before dispatch. Existing benchmark
and runtime sources remain unchanged. No automatic retry is authorized by this plan.

## Question and fixed case

Can the unchanged PyRUA `play_episode` Codex path, real SurRoL host/Robot,
ArmToolkit and MCP server complete one bounded, auditable interaction through
the already configured EasyCLIProxyAPI route?

- One episode: NeedleReach, development seed 0, `robot=surrol`, `arm=cells`.
- This scene has prior development exposure. It is an integration case, not a
  held-out evaluation or a success-rate comparison with the 100/200 runs.
- Retain the existing adapter/API/knowledge, native 50-step horizon, official
  backend verdict, pure feedback, on-demand images, full primitives, no guides.
- Use the stable SurRoL Python and existing plugin without reinstalling or
  editing upstream/adapter files. Freeze their actual hashes, including the
  documented plugin layer on PyRUA commit 20dbb21.
- Author Codex 0.155.1, exact installed binary and full native fallback catalog;
  requested and returned model `gpt-6-astra`, reasoning effort `high`.

## Bounded execution

| Boundary | Frozen value |
|---|---|
| Native policy wall budget | 180 seconds, measured using native runtime semantics |
| External execution deadline | 210 seconds including host boot; cleanup recorded separately |
| Python cells | 4; finish is accounted separately |
| Requests to the upstream Responses route | At most 8; no compact or websocket route |
| Planner starts | 1, using public `play_episode(max_attempts=1)` |
| Provider request/stream retries | Both 0; `PYRUALEAN_CODEX_RETRIES=0` |
| Guard absolute transaction limit | 180 seconds, with outer deadline still authoritative |
| Native CLI SSE idle timeout | Explicit 300000 ms, greater than guard buffering time; never a substitute for total deadline |
| MCP startup / tool timeout | 20 / 180 seconds |
| Guard request / response cap | 4 MiB / 16 MiB; bytes, not token counts |
| Native owned cgroup | MemoryMax 1.5 GiB, no swap, TasksMax 128, whole-group cleanup |

No successful response is substituted for a rejected, interrupted or timed-out
attempt. A single failure is retained, with no automatic model or scenario retry.
Provider-side work after disconnection is not known to be cancelled; incomplete
usage remains unknown. No monetary estimate is inferred from token counts.

Admit only with Windows free physical RAM >=3.5 GiB, WSL available >=2.5 GiB,
and no owned listener/worker from a prior attempt. Monitor Windows and WSL
availability; stop at Windows free <1.5 GiB or WSL available <1 GiB, or on stale
owner/monitor heartbeats. The complete guard/lifecycle implementation must be
tested without weights, provider calls or simulator calls before admission.
Do not stop the running repair campaign to make room.

## Explicit transport and capability differences

All Responses bytes are buffered through HTTP EOF and validated before **any**
tool-output bytes are released to Codex. This changes streaming latency and is
disclosed as a technical integration condition, not an exact paper transport
or latency measurement. The known incomplete-SSE fake fixture executed Python
before completion under direct streaming, so an after-the-fact audit is not
sufficient for this preflight.

Validation requires a consistent created/completed event stream, matching
response/item identities and complete tool arguments, the declared model,
nonnegative integer input/output/total usage with consistent sum, valid optional
usage details, approved tool names, and no known credential echo. Missing usage
is unknown, not zero, even if Codex exits successfully. Unsupported encodings,
malformed/oversized payloads and unsupported output forms are rejected before
release. Guard errors retain original evidence when it is safe to store. The
guard's absolute transaction timer starts when the accepted connection's handler
is set up. A header timer covers header reading; POST processing shares that
same absolute deadline through body reading, validation and release. The external
deadline remains authoritative for the whole episode and service lifecycle.

Request bodies remain byte-identical. Preserve end-to-end request headers,
including Codex User-Agent/Originator and duplicate headers; only hop-by-hop,
Host, authentication, framing and the explicit identity-encoding request may
change. The new guard and bridge must record safe header/body evidence for
comparison. Do not alter the existing 18317 Chat Completions bridge.

The native MCP Python and finish tools are enabled. Shell, file execution,
browser, computer, apps/plugins/hooks, multi-agent and unrelated builtins are
disabled through the pinned CLI's tested configuration. The four unavoidable
auxiliary schemas (`list_mcp_resources`, `list_mcp_resource_templates`,
`read_mcp_resource`, `request_user_input`) may remain advertised and must be
recorded; any actual request to call them is a pre-release rejection. The only
MCP server is the native PyRUA server; it advertises no resources capability,
and resources/templates listing is unsupported, not an invented empty array.

This is a native Codex/MCP mechanism preflight with restricted auxiliary
capabilities. It is not the full paper's Codex tool environment, LIBERO task
set, image path or original 700-instance benchmark.

## Isolation, identity and accounting

Use a newly claimed private Linux directory, new Codex home and fresh native
episode workspace. Refuse reused output paths. Do not copy old rollouts,
memory, skills, guides or prior experiment results into it. Generate a new
local bridge credential only at explicit execution, in a private 0600 file
inside a 0700 directory. It enters Codex only through a named environment
variable, never argv, TOML values, prompt or public artifacts. The upstream
credential remains in the existing Windows proxy worker. Do not read or change
the old 18317 credential or the upstream configuration outside that worker.

Own a separate audited 18318 bridge and its Windows workers. Verify port and
process ownership before launch and after cleanup; detached Codex sessions
must remain inside the owned cgroup. Verify real Windows in-flight cancellation
using a fake configuration/upstream before relying on WSL process termination.
Never kill unrelated listeners, workers or user apps. The existing cancellation
proof covers caller disconnect only. A separate Windows owner must still reap
precisely identified workers if the Linux listener or cgroup is terminated;
record any fallback termination separately from ordinary bridge cancellation.
Its worker uses an exact-byte copy of the frozen bridge script at a unique
owned path, bound to executable, config path, PID and creation time.

The guard scanner protects its own request/response archive. It does not scan
the existing bridge's earlier private raw audit. Keep that audit private (0700)
and review any publication independently; never claim automatic whole-chain
secret removal. Credentials or credential-bearing response bodies are not public
experimental artifacts.

Freeze and retain: plan/contract, runtime/adapter/guard/launcher/bridge source
hashes, binary/catalog/config hashes, native prompt/task card, safe environment
names, raw private guard/bridge bodies and their hashes, model/reasoning and
per-response usage, Codex events/rollouts, MCP tool turns, code cells, primitive
ledger, actual backend outcome, timeouts and cleanup evidence. Reconcile native
cumulative usage with raw provider totals; `turn.completed` is not a model-call
counter. Synthetic fixture tokens and outputs never enter real cost/results.

Before live dispatch, independently review the final guard's new fake fixtures:
bad metadata or incomplete SSE carrying a mock move must cause **zero MCP tool
starts**, and valid traffic must preserve body bytes. Include header forwarding,
absolute deadline through request read/validation/release, escaped/nested secret
redaction, client disconnection and detached-process cleanup. Earlier fixture
source snapshots do not validate later edited code.

Official current documentation describes custom provider authentication/header
configuration and provider idle/retry settings, but does not establish behavior
of the pinned 0.155.1 binary. Its actual fake launch remains the compatibility
evidence: [custom providers](https://learn.chatgpt.com/docs/config-file/config-advanced#custom-model-providers),
[provider tuning](https://learn.chatgpt.com/docs/config-file/config-advanced#azure-provider-and-per-provider-tuning).
