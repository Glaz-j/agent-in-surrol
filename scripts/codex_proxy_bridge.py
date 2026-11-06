"""Independent loopback HTTP/SSE bridge for Codex Responses traffic.

The Linux listener uses a local token; only the per-request Windows worker reads
the existing proxy configuration/key. Neither body nor SSE events are rewritten.
This module does not import, modify, or start the campaign's 18317 bridge.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import hashlib
import hmac
import http.client
import json
import math
import os
import re
import select
import selectors
import signal
import socket
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

MAX_BODY = 64 * 1024 * 1024
MAX_METADATA = 65536
HOP_HEADERS = frozenset({
    "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
    "proxy-connection", "te", "trailer", "transfer-encoding", "upgrade",
})
HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+\Z")
# Unknown/custom headers still travel upstream, but are never written to audit.
AUDIT_HEADERS = frozenset({
    "accept", "accept-encoding", "content-type", "content-encoding",
    "user-agent", "originator", "version", "openai-beta", "openai-version",
    "session_id", "x-client-request-id", "x-request-id", "request-id",
    "retry-after", "date", "cache-control", "openai-processing-ms",
})


class ClientDisconnected(ConnectionError):
    pass


class RequestDeadlineExceeded(TimeoutError):
    pass


class WorkerProtocolError(RuntimeError):
    pass


class AuditError(OSError):
    pass


class BridgeClosing(RuntimeError):
    pass


class ListenerSignal(BaseException):
    def __init__(self, signum):
        self.signum = signum


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validate_headers(headers) -> list[tuple[str, str]]:
    if not isinstance(headers, (list, tuple)):
        raise ValueError("headers must be name/value pairs")
    result = []
    for pair in headers:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError("invalid header pair")
        name, value = pair
        if not isinstance(name, str) or not HEADER_NAME.fullmatch(name):
            raise ValueError("invalid header name")
        if not isinstance(value, str) or any(
            ord(c) > 255 or ord(c) == 127 or (ord(c) < 32 and c != "\t") for c in value
        ):
            raise ValueError("invalid header value")
        result.append((name, value))
    return result


def end_to_end_headers(headers) -> list[tuple[str, str]]:
    """Keep duplicate end-to-end fields; regenerate framing and credentials."""
    checked = _validate_headers(headers)
    nominated = {
        part.strip().lower()
        for name, value in checked if name.lower() == "connection"
        for part in value.split(",") if part.strip()
    }
    removed = HOP_HEADERS | nominated | {"host", "authorization", "content-length"}
    return [(name, value) for name, value in checked if name.lower() not in removed]


def audit_headers(headers) -> list[list[str]]:
    return [[name, value] for name, value in headers if name.lower() in AUDIT_HEADERS]


def allowed_target(method: str, target: str) -> bool:
    """Only inference/model HTTP routes; preserve the original accepted query."""
    if not isinstance(target, str) or not target.startswith("/") or target.startswith("//"):
        return False
    if any(ord(c) < 33 or ord(c) > 126 for c in target) or "\\" in target:
        return False
    parts = urlsplit(target)
    if parts.scheme or parts.netloc or parts.fragment:
        return False
    return (method, parts.path) in {
        ("GET", "/v1/models"),
        ("POST", "/v1/responses"),
        ("POST", "/v1/responses/compact"),
    }


def worker(config_path: str) -> None:
    """Production: run under Windows Python; tests use a fake loopback upstream."""
    import yaml

    request = json.loads(sys.stdin.buffer.readline(MAX_BODY * 2))
    if not allowed_target(request["method"], request["path"]):
        raise ValueError("unsupported target")
    timeout = float(request["timeout_s"])
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("invalid timeout")
    headers = end_to_end_headers(request["headers"])
    body = base64.b64decode(request["body"], validate=True)
    if len(body) > MAX_BODY:
        raise ValueError("request too large")
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    keys = config.get("access", {}).get("api-keys") or config.get("api-keys")
    if not keys or not isinstance(keys[0], str):
        raise ValueError("no configured client credential")
    credential = "Bearer " + keys[0]
    _validate_headers([("Authorization", credential)])
    port = config.get("server", {}).get("port", config.get("port", 8317))
    conn = http.client.HTTPConnection("127.0.0.1", int(port), timeout=timeout)
    try:
        conn.putrequest(request["method"], request["path"], skip_accept_encoding=True)
        for name, value in headers:
            conn.putheader(name, value)
        conn.putheader("Authorization", credential)
        conn.putheader("Content-Length", str(len(body)))
        conn.putheader("Connection", "close")
        conn.endheaders(body)
        response = conn.getresponse()
        if response.status == 101:
            raise ValueError("WebSocket upgrade is not supported")
        meta = {"status": response.status,
                "headers": end_to_end_headers(response.getheaders())}
        encoded = json.dumps(meta, ensure_ascii=True).encode() + b"\n"
        if len(encoded) > MAX_METADATA:
            raise ValueError("upstream headers too large")
        sys.stdout.buffer.write(encoded)
        sys.stdout.buffer.flush()
        while chunk := response.read1(65536):
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
        if response.length not in (None, 0):
            raise ValueError("upstream body ended before Content-Length")
    finally:
        conn.close()


def _client_disconnected(connection: socket.socket) -> bool:
    readable, _, _ = select.select([connection], [], [], 0)
    if not readable:
        return False
    try:
        connection.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT)
        # One request per connection: EOF cancels; pipelined extra bytes also
        # cancel instead of masking a later EOF behind unread client data.
        return True
    except BlockingIOError:
        return False
    except (ConnectionResetError, OSError):
        return True


def _stop_worker(proc: subprocess.Popen, *, grace_s: float = 1.0) -> None:
    lock = getattr(proc, "_codex_bridge_stop_lock", None)
    if lock is None:  # Standalone relay tests have no server registry.
        lock = proc._codex_bridge_stop_lock = threading.Lock()
    with lock:
        try:
            if proc.poll() is None:
                with contextlib.suppress(ProcessLookupError):
                    proc.terminate()
            try:
                proc.wait(timeout=grace_s)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=grace_s)
        finally:
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    pipe.close()


def relay_worker(proc, payload, connection, on_header, on_chunk, *, timeout_s=900,
                 poll_s=0.1, cleanup_grace_s=1.0) -> None:
    """Bound stdin, metadata, streaming and caller backpressure by one deadline."""
    deadline = time.monotonic() + timeout_s
    pending = memoryview(json.dumps(dict(payload, timeout_s=timeout_s)).encode() + b"\n")
    metadata = bytearray()
    response_started = False
    try:
        with selectors.DefaultSelector() as selector:
            os.set_blocking(proc.stdin.fileno(), False)
            os.set_blocking(proc.stdout.fileno(), False)
            selector.register(proc.stdin, selectors.EVENT_WRITE, "stdin")
            selector.register(proc.stdout, selectors.EVENT_READ, "stdout")
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RequestDeadlineExceeded("total request deadline")
                if _client_disconnected(connection):
                    raise ClientDisconnected("caller disconnected")
                connection.settimeout(min(poll_s, remaining))
                for key, _ in selector.select(min(poll_s, remaining)):
                    if key.data == "stdin":
                        try:
                            count = os.write(proc.stdin.fileno(), pending[:65536])
                        except BlockingIOError:
                            continue
                        except BrokenPipeError as exc:
                            raise WorkerProtocolError("worker closed request pipe") from exc
                        pending = pending[count:]
                        if not pending:
                            selector.unregister(proc.stdin)
                            proc.stdin.close()
                        continue
                    try:
                        chunk = os.read(proc.stdout.fileno(), 65536)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        if not response_started:
                            raise WorkerProtocolError("worker returned no response metadata")
                        try:
                            code = proc.wait(timeout=cleanup_grace_s)
                        except subprocess.TimeoutExpired as exc:
                            raise WorkerProtocolError("worker closed stream without exiting") from exc
                        if code != 0:
                            raise WorkerProtocolError("worker failed during response")
                        return
                    if not response_started:
                        metadata.extend(chunk)
                        newline = metadata.find(b"\n")
                        if (newline < 0 and len(metadata) >= MAX_METADATA) or newline >= MAX_METADATA:
                            raise WorkerProtocolError("worker metadata too large")
                        if newline < 0:
                            continue
                        line, chunk = bytes(metadata).split(b"\n", 1)
                        try:
                            meta = json.loads(line)
                            status = meta["status"]
                            if type(status) is not int or not 200 <= status <= 599:
                                raise ValueError("invalid final status")
                            meta = {"status": status, "headers": end_to_end_headers(meta["headers"])}
                        except (ValueError, KeyError, TypeError) as exc:
                            raise WorkerProtocolError("invalid worker metadata") from exc
                        on_header(meta)
                        response_started = True
                    if chunk:
                        on_chunk(chunk)
    finally:
        _stop_worker(proc, grace_s=cleanup_grace_s)


def _write_private(path: Path, data: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)


class RequestAudit:
    """Opt-in exact body capture; metadata uses a small non-secret header allowlist."""
    def __init__(self, root: Path, method: str, target: str, headers, body: bytes, max_bytes: int):
        self.directory = root / uuid.uuid4().hex
        self.directory.mkdir(mode=0o700)
        self.response_file = None
        self.response_size = 0
        self.response_hash = hashlib.sha256()
        self.max_bytes = max_bytes
        self.started = time.monotonic()
        self.started_at = _utc()
        self.response_status = None
        _write_private(self.directory / "request.bin", body)
        self._json("request.json", {
            "schema": "codex-bridge-request-v1", "started_at": self.started_at,
            "method": method, "target": target, "headers": audit_headers(headers),
            "header_policy": "allowlist; credentials/cookies/unknown headers omitted",
            "body": "request.bin", "body_bytes": len(body),
            "body_sha256": hashlib.sha256(body).hexdigest(),
        })

    def _json(self, name, value):
        _write_private(self.directory / name, (json.dumps(value, indent=2) + "\n").encode())

    def header(self, meta):
        self.response_status = meta["status"]
        self._json("response.json", {"schema": "codex-bridge-response-v1",
                   "received_at": _utc(), "status": meta["status"],
                   "headers": audit_headers(meta["headers"]), "body": "response.bin"})
        fd = os.open(self.directory / "response.bin", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        self.response_file = os.fdopen(fd, "wb")

    def chunk(self, data):
        if self.response_size + len(data) > self.max_bytes:
            raise AuditError("response audit byte limit")
        self.response_file.write(data)
        self.response_hash.update(data)
        self.response_size += len(data)

    def finish(self, outcome, proc=None):
        if self.response_file is not None:
            self.response_file.close()
        self._json("execution.json", {
            "schema": "codex-bridge-execution-v1", "outcome": outcome,
            "started_at": self.started_at, "finished_at": _utc(),
            "wall_s": round(time.monotonic() - self.started, 6),
            "upstream_status": self.response_status,
            "worker_pid": proc.pid if proc else None,
            "worker_exit_code": proc.returncode if proc else None,
            "response_bytes_recorded": self.response_size,
            "response_sha256": self.response_hash.hexdigest(),
            "capture_complete": outcome == "completed",
            "capture_semantics": "bytes received from worker, not proof of caller receipt",
        })


class BridgeServer(ThreadingHTTPServer):
    """Own accepted sockets/workers so listener shutdown also cancels requests."""
    daemon_threads = True

    def __init__(self, address, handler, spawn_factory):
        self.spawn_factory = spawn_factory
        self.stopping = threading.Event()
        self._registry = threading.Condition()
        self._connections = set()
        self._workers = set()
        self._serving_thread = None
        super().__init__(address, handler)

    def serve_forever(self, poll_interval=.1):
        with self._registry:
            if self.stopping.is_set():
                return
            self._serving_thread = threading.get_ident()
        try:
            super().serve_forever(poll_interval=poll_interval)
        finally:
            with self._registry:
                self._serving_thread = None
                self._registry.notify_all()

    def process_request(self, request, client_address):
        with self._registry:
            if self.stopping.is_set():
                self.shutdown_request(request)
                return
            self._connections.add(request)
        try:
            super().process_request(request, client_address)
        except BaseException:
            with self._registry:
                self._connections.discard(request)
                self._registry.notify_all()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            with self._registry:
                self._connections.discard(request)
                self._registry.notify_all()

    def start_worker(self, *args, **kwargs):
        # Serialize spawn+registration with the shutdown snapshot. A process
        # cannot appear after shutdown has taken ownership of the registry.
        with self._registry:
            if self.stopping.is_set():
                raise BridgeClosing("listener is closing")
            proc = self.spawn_factory(*args, **kwargs)
            proc._codex_bridge_stop_lock = threading.Lock()
            self._workers.add(proc)
            return proc

    def release_worker(self, proc):
        try:
            _stop_worker(proc)
        finally:
            with self._registry:
                self._workers.discard(proc)
                self._registry.notify_all()

    def server_close(self):
        with self._registry:
            self.stopping.set()
            connections, workers = list(self._connections), list(self._workers)
        # shutdown() must never run on the serve_forever thread itself.
        if self._serving_thread is not None and self._serving_thread != threading.get_ident():
            self.shutdown()
        super().server_close()
        for connection in connections:
            with contextlib.suppress(OSError):
                connection.shutdown(socket.SHUT_RDWR)
            connection.close()
        for proc in workers:
            self.release_worker(proc)
        # Allow handler finally blocks to finish audit records. Worker cleanup
        # above is explicit even if a daemon handler cannot finish local I/O.
        until = time.monotonic() + 5
        with self._registry:
            while self._connections and time.monotonic() < until:
                self._registry.wait(timeout=max(0, until - time.monotonic()))


def create_server(args, *, spawn_worker=subprocess.Popen):
    """Construct, but do not start, a loopback-only listener (also used by tests)."""
    token = Path(args.token_file).read_text(encoding="utf-8").strip()
    if len(token) < 24 or any(ord(c) < 33 or ord(c) > 126 for c in token):
        raise ValueError("local token must be at least 24 printable ASCII characters")
    if not math.isfinite(args.request_timeout) or args.request_timeout <= 0:
        raise ValueError("request timeout must be finite and positive")
    if args.audit_max_bytes <= 0:
        raise ValueError("audit byte limit must be positive")
    audit_root = Path(args.audit_dir) if args.audit_dir else None
    if audit_root:
        audit_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Refuse existing broad permissions instead of modifying another directory.
        if audit_root.stat().st_mode & 0o077:
            raise ValueError("audit directory must be private (mode 0700)")

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def setup(self):
            super().setup()
            self.connection.settimeout(args.request_timeout)

        def log_message(self, *_args):
            pass

        def handle_expect_100(self):
            self.send_error(417, "Expect is unsupported")
            return False

        def do_GET(self):
            self.forward()

        def do_POST(self):
            self.forward()

        def forward(self):
            started = time.monotonic()
            deadline = started + args.request_timeout
            self.close_connection = True
            auth = self.headers.get_all("Authorization", [])
            if len(auth) != 1 or not hmac.compare_digest(auth[0].encode(), ("Bearer " + token).encode()):
                self.send_error(401)
                return
            connections = ",".join(self.headers.get_all("Connection", [])).lower().split(",")
            if self.headers.get("Upgrade") or any(v.strip() == "upgrade" for v in connections):
                self.send_error(426, "WebSocket upgrades are unsupported")
                return
            if not allowed_target(self.command, self.path):
                self.send_error(404)
                return
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get_all("Transfer-Encoding") or len(lengths) > 1:
                self.send_error(400, "ambiguous or unsupported request framing")
                return
            if not lengths and self.command == "POST":
                self.send_error(411)
                return
            if lengths and not re.fullmatch(r"[0-9]+", lengths[0]):
                self.send_error(400, "invalid Content-Length")
                return
            size = int(lengths[0]) if lengths else 0
            if size > MAX_BODY:
                self.send_error(413)
                return
            try:
                headers = end_to_end_headers(list(self.headers.raw_items()))
            except ValueError:
                self.send_error(400, "invalid headers")
                return
            data = bytearray()
            try:
                while len(data) < size:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise RequestDeadlineExceeded()
                    self.connection.settimeout(remaining)
                    chunk = self.rfile.read1(min(65536, size - len(data)))
                    if not chunk:
                        return
                    data.extend(chunk)
            except (TimeoutError, OSError):
                with contextlib.suppress(OSError):
                    self.send_error(408, "request body deadline")
                return
            body = bytes(data)
            proc = None
            audit = None
            response_started = False
            outcome = "bridge_error"

            def on_header(meta):
                nonlocal response_started
                if audit:
                    audit.header(meta)
                self.send_response_only(meta["status"])
                for name, value in meta["headers"]:
                    self.send_header(name, value)
                self.send_header("Connection", "close")
                self.end_headers()
                response_started = True

            def on_chunk(chunk):
                if audit:
                    audit.chunk(chunk)
                self.wfile.write(chunk)
                self.wfile.flush()

            try:
                if audit_root:
                    audit = RequestAudit(audit_root, self.command, self.path, headers, body, args.audit_max_bytes)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RequestDeadlineExceeded()
                proc = self.server.start_worker(
                    [args.windows_python, "-u", args.windows_script, "--worker-config", args.config],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RequestDeadlineExceeded()
                payload = {"method": self.command, "path": self.path, "headers": headers,
                           "body": base64.b64encode(body).decode("ascii")}
                relay_worker(proc, payload, self.connection, on_header, on_chunk, timeout_s=remaining)
                outcome = "completed"
            except RequestDeadlineExceeded:
                outcome = "deadline_exceeded"
                if not response_started:
                    with contextlib.suppress(OSError):
                        self.send_error(504, "total proxy deadline")
            except BridgeClosing:
                outcome = "server_shutdown"
            except WorkerProtocolError:
                outcome = "worker_error"
                if not response_started:
                    with contextlib.suppress(OSError):
                        self.send_error(502, "proxy worker failed")
            except (ClientDisconnected, BrokenPipeError, ConnectionResetError):
                outcome = "caller_disconnected"
            except TimeoutError:
                outcome = "caller_write_timeout"
            except OSError:
                outcome = "audit_or_io_error"
                if not response_started:
                    with contextlib.suppress(OSError):
                        self.send_error(502, "proxy I/O failed")
            except ValueError:
                # Shutdown can close a registered pipe while the handler is
                # between selector readiness and fileno()/read().
                if not self.server.stopping.is_set():
                    raise
                outcome = "server_shutdown"
            finally:
                if proc is not None:
                    self.server.release_worker(proc)
                if self.server.stopping.is_set():
                    outcome = "server_shutdown"
                if audit is not None:
                    with contextlib.suppress(OSError):
                        audit.finish(outcome, proc)

    return BridgeServer(("127.0.0.1", args.port), Handler, spawn_worker)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-config")
    parser.add_argument("--windows-python")
    parser.add_argument("--windows-script")
    parser.add_argument("--config")
    parser.add_argument("--token-file")
    parser.add_argument("--port", type=int, default=18318)
    parser.add_argument("--request-timeout", type=float, default=900)
    parser.add_argument("--audit-dir", help="opt-in private raw body audit directory")
    parser.add_argument("--audit-max-bytes", type=int, default=128 * 1024 * 1024,
                        help="maximum captured response bytes per request; excess cancels request")
    args = parser.parse_args()
    if args.worker_config:
        try:
            worker(args.worker_config)
        except Exception:
            # Never print upstream bodies, configuration or credential-bearing errors.
            raise SystemExit("proxy worker failed") from None
        return
    if sys.platform != "linux":
        parser.error("listener runs on Linux/WSL; worker runs with Windows Python")
    if not all((args.windows_python, args.windows_script, args.config, args.token_file)):
        parser.error("listener requires Windows Python/script/config and local token file")
    if not 0 <= args.port <= 65535:
        parser.error("invalid port")
    server = create_server(args)
    previous_handlers = {}

    def stop(signum, _frame):
        raise ListenerSignal(signum)

    code = 0
    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous_handlers[signum] = signal.signal(signum, stop)
        print(json.dumps({"status": "listening", "host": "127.0.0.1",
                          "port": server.server_port, "websocket": False,
                          "audit": bool(args.audit_dir)}), flush=True)
        server.serve_forever()
    except ListenerSignal as exc:
        code = 128 + exc.signum
    except KeyboardInterrupt:
        code = 130
    finally:
        for signum in previous_handlers:
            signal.signal(signum, signal.SIG_IGN)
        try:
            server.server_close()
        finally:
            for signum, previous in previous_handlers.items():
                signal.signal(signum, previous)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
