# Independent Codex HTTP/SSE bridge

`scripts/codex_proxy_bridge.py` adds an independently started, loopback-only
listener, default port **18318**. It does not import or change the existing
`scripts/wsl_proxy_bridge.py`, its worker, or the running 18317 service.
No real provider request or resident bridge was started during implementation.

The intended route is Codex → WSL `127.0.0.1:18318` → a per-request Windows
Python worker → the existing Windows `127.0.0.1:<configured port>` proxy.
The listener accepts a disposable bridge token from a file. Only the Windows
worker reads the existing proxy configuration and replaces Authorization with
its configured client key. Keys are absent from process arguments and logs.

## HTTP contract

Supported targets, including their original query strings:

- GET `/v1/models`
- POST `/v1/responses`
- POST `/v1/responses/compact`

Absolute-form URLs and other paths are rejected. `compact` goes to that actual
upstream path; an upstream 404/other error is returned unchanged. WebSocket
upgrades receive 426 and are **not supported**. Chunked request uploads and
ambiguous Content-Length headers are rejected; POST requires a Content-Length,
with a 64 MiB request-body limit. Each downstream connection carries one request;
extra pipelined request bytes cancel the active worker.

Both directions preserve duplicate end-to-end headers, including Codex
User-Agent, Originator, version/session fields, provider request IDs and retry
information. Fixed hop-by-hop fields and fields named by `Connection` are
removed. The worker generates Host, one Authorization and the request body's
Content-Length. Response framing uses connection-close; upstream
Transfer-Encoding, Trailer and Content-Length are removed. Compressed response
representation bytes and Content-Encoding stay together. HTTP status and body
content are not converted into a different API format.

The worker reads/flushes response chunks and the listener forwards/flushes them
incrementally. JSON and SSE bodies are never parsed, repaired, reserialized or
given synthetic completion/error events. The stream can therefore end after an
already-forwarded HTTP 200 when a deadline, disconnect or worker failure occurs;
the caller must treat an incomplete model event sequence as incomplete.

The absolute request budget starts after HTTP headers have been parsed and
includes receiving the body, sending worker stdin and forwarding the response.
Continuous upstream output does not renew it. Header reception has a socket
idle timeout; this is not an absolute slow-header deadline. Socket writes are
bounded, caller disconnects cancel the worker, and terminate/kill/wait closes its
pipes. Listener shutdown registers accepted connections and workers, prevents a
spawn from escaping the shutdown snapshot, closes in-flight sockets and explicitly
terminates/kills/reaps workers. SIGINT and SIGTERM run this cleanup without calling
`shutdown()` from its own serving thread. Handler audit finalizers get a bounded
five-second drain period; interrupted captures are marked `server_shutdown`, not
completed. The implementation preserves the earlier WSL interop process strategy;
the tests below use Linux subprocesses and do not independently establish
Windows-child termination behavior through WSL interop.

## Optional private body audit

`--audit-dir` enables per-request directories containing:

- `request.bin` and `request.json`: exact input body, method/target, timestamp,
  byte count, SHA256 and permitted header metadata.
- `response.bin` and `response.json`: received response representation bytes,
  upstream status and permitted headers.
- `execution.json`: outcome, elapsed time, worker PID/exit status, captured
  response size/hash and `capture_complete`.

Audit headers use a small allowlist. Authorization, Proxy-Authorization,
Cookie, Set-Cookie and unknown/custom headers are omitted from audit metadata
even when an end-to-end field is forwarded. This is not a general secret scanner:
even an allowlisted request ID can contain a secret supplied by a client. The raw
bodies and target are not redacted: they contain task prompts, images/code and provider responses. Keep
these files private and review them before publication. Do not put credentials
in the request body or URL. This audit does not read the proxy's private logs.

New directories use mode 0700 and files mode 0600; an existing audit root with
broader access is rejected rather than chmod'd. Use the WSL Linux filesystem,
where these permissions are meaningful. The default response capture limit is
128 MiB per request (`--audit-max-bytes`). Exceeding it or an audit I/O failure
cancels forwarding; there is no silent fallback to an unrecorded successful run.
A missing execution file is incomplete evidence. `capture_complete=true` means
the worker's entire HTTP body was captured, **not** that the model succeeded,
that an SSE terminal event was valid, or that the caller received every byte.
The audit records bytes before their downstream write.

Every transport attempt gets a separate directory. A later experiment auditor
must parse actual request reasoning/model fields, reply-reported model, usage,
tool-call/image content and SSE terminal events. This bridge neither validates
those semantics nor proves which provider engine produced a reported model ID.

## Explicit future startup

The following is a launch template, not a record of an executed command. Use a
verified Windows Python with PyYAML; its WSL executable path is supplied as
`WINDOWS_PYTHON`. The token file must contain at least 24 printable ASCII
characters and is not passed as an argument value. No existing provider config,
firewall, listener or account setting needs to be edited.

```bash
/home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  /mnt/e/so101/project_trials/pyrua-surrol/scripts/codex_proxy_bridge.py \
  --windows-python "$WINDOWS_PYTHON" \
  --windows-script 'E:\so101\project_trials\pyrua-surrol\scripts\codex_proxy_bridge.py' \
  --config 'C:\Users\Administrator\Downloads\EasyCLIProxyAPI-v0.3.12\EasyCLIProxyAPI-v0.3.12-Windows-amd64\cpa-core\config.yaml' \
  --token-file /home/robotics/.config/pyrua-surrol/bridge-token \
  --port 18318 --request-timeout 900 \
  --audit-dir /home/robotics/projects/pyrua-libero-paper-env/local-state/codex-proxy-audit
```

Omit `--audit-dir` to disable body capture. Startup prints only listener address,
port and feature booleans. The independent listener should be supervised and
stopped by the task that explicitly starts it. The model/environment services
are separate and are not launched by this script.

For PyRUA, route with `--base-url http://127.0.0.1:18318/v1` and
`--api-key-env OPENAI_API_KEY`, supplying the local bridge token through the
child environment. `--codex-home` is a **PyRUA flag** selecting an isolated
Codex child home. Do not use the repository's SurRoL proxy launcher for the
isolated LIBERO source: it rewrites PYTHONPATH to the older adapter checkout.

A Codex custom provider uses `wire_api="responses"`; its separately reviewed
configuration should disable WebSocket use because this bridge is HTTP/SSE only.
See [official provider configuration](https://learn.chatgpt.com/docs/config-file/config-advanced#custom-model-providers)
and [gateway compatibility](https://learn.chatgpt.com/docs/enterprise/gateway-compatibility#requests-and-endpoints).
The specific pinned Codex binary's settings support and a real tool/SSE
conversation remain to be checked in the separately chosen preflight window.

## Validation

Only fake loopback upstreams and synthetic workers were used:

```bash
cd /mnt/e/so101/project_trials/pyrua-surrol
PYTHONDONTWRITEBYTECODE=1 \
  /home/robotics/projects/pyrua-surrol-compatible-env/bin/python \
  -m unittest discover -s tests -p test_codex_proxy_bridge.py -v
```

All **27 tests passed**. They cover duplicate headers, secret-header audit
omission, replacement credentials with no secrets in argv, incremental exact SSE
bytes, dechunking, gzip representation preservation, real compact 404 and 429
metadata, query forwarding, WebSocket rejection, ambiguous framing, a slow
upload's absolute deadline, malformed/oversized worker metadata, truncated
upstream failure, audit quota failure, silent/continuously emitting workers,
caller disconnect before/during response, caller backpressure, pipelining cancellation, blocked stdin,
and SIGTERM-resistant worker cleanup. Additional lifecycle tests close a listener
with an active stream or blocked worker, exercise the shutdown/spawn race, and
send both SIGINT and SIGTERM to a real temporary CLI process while a fake request
is in flight; workers are reaped and audit records remain incomplete.
Temporary servers and workers are torn
down by the tests. No model, simulator or external provider was contacted.
