"""Loopback-only WSL bridge to an existing Windows EasyCLIProxyAPI.

No firewall or proxy configuration changes. Each request uses a Windows Python
worker over stdio; the real credential is read only by that Windows worker.
The WSL listener accepts a disposable local bridge token, not the provider key.
This is transport only: model requests and returned JSON are not rewritten.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import hmac
import http.client
import json
import os
import select
import selectors
import socket
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ALLOWED_PATHS = {"/v1/models", "/v1/chat/completions", "/v1/responses"}


def worker(config_path: str) -> None:
    import yaml

    request = json.loads(sys.stdin.buffer.readline())
    if request["path"] not in ALLOWED_PATHS:
        raise ValueError("unsupported proxy endpoint")
    config = yaml.safe_load(Path(config_path).read_text(encoding="utf-8"))
    keys = config.get("access", {}).get("api-keys") or config.get("api-keys")
    if not keys:
        raise ValueError("no configured client credential")
    port = config.get("server", {}).get("port", config.get("port", 8317))
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=request.get("timeout_s", 900))
    try:
        conn.request(request["method"], request["path"],
                     body=base64.b64decode(request["body"]),
                     headers={"Authorization": "Bearer " + keys[0],
                              "Content-Type": "application/json"})
        response = conn.getresponse()
        header = {"status": response.status,
                  "content_type": response.getheader("Content-Type", "application/json")}
        sys.stdout.buffer.write(json.dumps(header).encode() + b"\n")
        sys.stdout.buffer.flush()
        while chunk := response.read1(65536):
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
    finally:
        conn.close()


class ClientDisconnected(ConnectionError):
    """The HTTP caller closed its socket; the provider work must be cancelled."""


class RequestDeadlineExceeded(TimeoutError):
    """A total deadline, including responses that continue streaming forever."""


class WorkerProtocolError(RuntimeError):
    """The local worker failed before it returned a valid HTTP response."""


def _client_disconnected(connection: socket.socket) -> bool:
    # select avoids a blocking recv when BaseHTTPRequestHandler set a socket timeout.
    readable, _, _ = select.select([connection], [], [], 0)
    if not readable:
        return False
    try:
        return connection.recv(1, socket.MSG_PEEK | socket.MSG_DONTWAIT) == b""
    except BlockingIOError:
        return False
    except (ConnectionResetError, OSError):
        return True


def _stop_worker(proc: subprocess.Popen, *, grace_s: float = 1.0) -> None:
    """Terminate, force-kill if needed, reap, and release both pipe handles."""
    try:
        if proc.poll() is None:
            try:
                proc.terminate()
            except ProcessLookupError:
                pass
        try:
            proc.wait(timeout=grace_s)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=grace_s)
    finally:
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe is not None:
                pipe.close()


def relay_worker(proc: subprocess.Popen, payload: dict, connection: socket.socket,
                 on_header, on_chunk, *, timeout_s: float = 900,
                 poll_s: float = 0.1, cleanup_grace_s: float = 1.0) -> None:
    """Forward pipes on Linux/WSL without unbounded reads or writes.

    The Windows worker remains an ordinary child of WSL's interoperability
    process: terminating that Popen handle also terminates Windows Python.
    stdout is read with os.read rather than buffered readline/read1 so a partial
    metadata line cannot block cancellation. The same deadline covers stdin.
    """
    deadline = time.monotonic() + timeout_s
    request = dict(payload, timeout_s=timeout_s)
    pending = memoryview(json.dumps(request).encode() + b"\n")
    header = bytearray()
    response_started = False
    assert proc.stdin is not None and proc.stdout is not None
    try:
        with selectors.DefaultSelector() as selector:
            os.set_blocking(proc.stdin.fileno(), False)
            os.set_blocking(proc.stdout.fileno(), False)
            selector.register(proc.stdin, selectors.EVENT_WRITE, "stdin")
            selector.register(proc.stdout, selectors.EVENT_READ, "stdout")
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise RequestDeadlineExceeded("proxy request exceeded its total time limit")
                if _client_disconnected(connection):
                    raise ClientDisconnected("proxy caller disconnected")
                # Bounded socket writes prevent a client that stopped reading
                # from blocking cleanup of the paid provider request.
                connection.settimeout(min(poll_s, remaining))
                for key, _events in selector.select(min(poll_s, remaining)):
                    if key.data == "stdin":
                        try:
                            count = os.write(proc.stdin.fileno(), pending[:65536])
                        except BlockingIOError:
                            continue
                        except BrokenPipeError as exc:
                            raise WorkerProtocolError("worker closed its request pipe") from exc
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
                            raise WorkerProtocolError("worker did not return response metadata")
                        return
                    if not response_started:
                        header.extend(chunk)
                        if b"\n" not in header:
                            if len(header) > 65536:
                                raise WorkerProtocolError("worker response metadata is too large")
                            continue
                        line, chunk = bytes(header).split(b"\n", 1)
                        try:
                            meta = json.loads(line)
                            status = meta["status"]
                            content_type = meta["content_type"]
                            if not isinstance(status, int) or not 100 <= status <= 599:
                                raise ValueError("invalid status")
                            if not isinstance(content_type, str) or "\r" in content_type or "\n" in content_type:
                                raise ValueError("invalid content type")
                        except (ValueError, KeyError, TypeError) as exc:
                            raise WorkerProtocolError("worker returned invalid response metadata") from exc
                        on_header(meta)
                        response_started = True
                    if chunk:
                        on_chunk(chunk)
    finally:
        _stop_worker(proc, grace_s=cleanup_grace_s)


def serve(args: argparse.Namespace) -> None:
    token = Path(args.token_file).read_text(encoding="utf-8").strip()
    if len(token) < 24:
        raise ValueError("bridge token must contain at least 24 characters")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *values: object) -> None:
            # Never log request headers, credentials, prompts, or generated code.
            pass

        def do_GET(self) -> None:
            self.forward()

        def do_POST(self) -> None:
            self.forward()

        def forward(self) -> None:
            started = time.monotonic()
            if not hmac.compare_digest(self.headers.get("Authorization", ""), "Bearer " + token):
                self.send_error(401)
                return
            if self.path not in ALLOWED_PATHS:
                self.send_error(404)
                return
            if self.headers.get("Transfer-Encoding"):
                self.send_error(411)
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_error(400)
                return
            if not 0 <= size <= 64 * 1024 * 1024:
                self.send_error(413)
                return
            self.connection.settimeout(args.request_timeout)
            try:
                body = self.rfile.read(size)
            except (OSError, TimeoutError):
                return
            if len(body) != size:
                return
            remaining = args.request_timeout - (time.monotonic() - started)
            if remaining <= 0:
                self.send_error(408)
                return
            payload = {"method": self.command, "path": self.path,
                       "body": base64.b64encode(body).decode("ascii")}
            proc = subprocess.Popen(
                [args.windows_python, "-u", args.windows_script, "--worker-config", args.config],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
            )
            response_started = False
            self.close_connection = True

            def on_header(meta: dict) -> None:
                nonlocal response_started
                response_started = True
                self.send_response(meta["status"])
                self.send_header("Content-Type", meta["content_type"])
                self.send_header("Connection", "close")
                self.end_headers()

            def on_chunk(chunk: bytes) -> None:
                self.wfile.write(chunk)
                self.wfile.flush()

            try:
                relay_worker(proc, payload, self.connection, on_header, on_chunk,
                             timeout_s=remaining)
            except RequestDeadlineExceeded:
                if not response_started:
                    with contextlib.suppress(OSError):
                        self.send_error(504, "Proxy request time limit exceeded")
            except WorkerProtocolError:
                if not response_started:
                    with contextlib.suppress(OSError):
                        self.send_error(502, "Windows proxy worker did not return a response")
            except (ClientDisconnected, BrokenPipeError, ConnectionResetError, TimeoutError):
                pass

    print(json.dumps({"status": "listening", "host": "127.0.0.1", "port": args.port}), flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-config")
    parser.add_argument("--windows-python")
    parser.add_argument("--windows-script")
    parser.add_argument("--config")
    parser.add_argument("--token-file")
    parser.add_argument("--port", type=int, default=18317)
    parser.add_argument("--request-timeout", type=float, default=900,
                        help="total forwarding deadline in seconds, including streamed replies")
    args = parser.parse_args()
    if args.worker_config:
        worker(args.worker_config)
    else:
        if not all((args.windows_python, args.windows_script, args.config, args.token_file)):
            parser.error("server requires --windows-python, --windows-script, --config and --token-file")
        if sys.platform != "linux":
            parser.error("the bridge server runs under Linux/WSL; --worker-config runs on Windows")
        if args.request_timeout <= 0:
            parser.error("--request-timeout must be positive")
        serve(args)


if __name__ == "__main__":
    main()
