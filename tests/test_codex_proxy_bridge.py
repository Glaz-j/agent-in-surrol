"""Fake loopback HTTP/SSE and subprocess tests; never contact a provider."""
import argparse
import gzip
import hashlib
import http.client
import importlib.util
import json
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "codex_proxy_bridge.py"
SPEC = importlib.util.spec_from_file_location("codex_proxy_bridge", SCRIPT)
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


class HeaderTests(unittest.TestCase):
    def test_both_hop_lists_credentials_and_framing_removed_duplicates_retained(self):
        headers = [("Connection", "X-Hop, keep-alive"), ("X-Hop", "gone"),
                   ("hOsT", "untrusted"), ("Authorization", "local-secret"),
                   ("Proxy-Authorization", "proxy-secret"), ("Transfer-Encoding", "chunked"),
                   ("Content-Length", "99"), ("User-Agent", "codex_cli_rs/0.155.1"),
                   ("Originator", "codex_cli_rs"), ("OpenAI-Beta", "a"),
                   ("OpenAI-Beta", "b"), ("Content-Encoding", "gzip")]
        self.assertEqual(bridge.end_to_end_headers(headers), headers[-5:])

    def test_header_injection_rejected(self):
        for bad in [[("X-Test", "a\r\nInjected: b")], [("bad name", "value")],
                    [("X-Test", "a\x00b")], [("X-Test", "\u2603")], ["not-a-pair"]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bridge.end_to_end_headers(bad)

    def test_routes_accept_original_queries_but_not_absolute_targets_or_ws(self):
        self.assertTrue(bridge.allowed_target("POST", "/v1/responses/compact?mode=a%20b"))
        self.assertTrue(bridge.allowed_target("GET", "/v1/models?client_version=0.155.1"))
        for target in ["http://elsewhere/v1/responses", "//elsewhere/v1/responses",
                       "/v1/responses#fragment", "/v1/responses%2Fcompact",
                       "/v1/responses\r\n", "/v1/responses/../management"]:
            self.assertFalse(bridge.allowed_target("POST", target))
        self.assertFalse(bridge.allowed_target("GET", "/v1/responses"))

    def test_audit_omits_unknown_headers_instead_of_guessing_their_secrecy(self):
        self.assertEqual(bridge.audit_headers([("Authorization", "secret"), ("Cookie", "secret"),
                         ("Set-Cookie", "secret"), ("X-Private", "secret"),
                         ("User-Agent", "codex"), ("Retry-After", "3")]),
                         [["User-Agent", "codex"], ["Retry-After", "3"]])


@unittest.skipUnless(sys.platform == "linux", "listener runs in Linux/WSL")
class LocalIntegrationTests(unittest.TestCase):
    token = "fake-local-bridge-token-for-tests-only"
    upstream_key = "fake-provider-key-for-local-test-only"
    prefix = b'event: response.created\r\ndata: {"id":"fake","text":"\xe6\xb5\x8b"}\r\n\r\n'
    suffix = b'event: response.completed\ndata: {"model":"gpt-6-astra","usage":{"total_tokens":3}}\n\n'

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.seen = []
        self.processes = []
        self.release = threading.Event()
        owner = self

        class FakeUpstream(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args):
                pass

            def do_GET(self):
                self.do_POST()

            def do_POST(self):
                body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                owner.seen.append({"path": self.path, "method": self.command,
                                   "headers": list(self.headers.raw_items()), "body": body})
                self.close_connection = True
                if "stream" in self.path:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Transfer-Encoding", "chunked")
                    self.send_header("Trailer", "X-Trailer")
                    self.end_headers()
                    try:
                        self.wfile.write(f"{len(owner.prefix):x}\r\n".encode() + owner.prefix + b"\r\n")
                        self.wfile.flush()
                        owner.release.wait(3)
                        self.wfile.write(f"{len(owner.suffix):x}\r\n".encode() + owner.suffix +
                                         b"\r\n0\r\nX-Trailer: omitted\r\n\r\n")
                        self.wfile.flush()
                    except OSError:
                        pass
                    return
                data = b'{"error":"compact is not implemented by this fake upstream"}' \
                    if self.path.startswith("/v1/responses/compact") else b'{"output":[],"model":"gpt-6-astra"}'
                status = 404 if self.path.startswith("/v1/responses/compact") else 200
                if "rate" in self.path:
                    status, data = 429, b'{"error":"rate_limited"}'
                if "gzip" in self.path:
                    data = gzip.compress(data, mtime=0)
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("X-Request-ID", "fake-request-123")
                self.send_header("Retry-After", "7")
                self.send_header("Set-Cookie", "private-cookie-one=secret")
                self.send_header("Set-Cookie", "private-cookie-two=secret")
                self.send_header("Connection", "close, X-Upstream-Hop")
                self.send_header("X-Upstream-Hop", "must-not-forward")
                self.send_header("X-Unknown-Secret", "unrecorded-secret")
                if "gzip" in self.path:
                    self.send_header("Content-Encoding", "gzip")
                self.send_header("Content-Length", str(len(data) + (5 if "truncated" in self.path else 0)))
                self.end_headers()
                self.wfile.write(data)
                self.wfile.flush()

        self.upstream = ThreadingHTTPServer(("127.0.0.1", 0), FakeUpstream)
        self.upstream.daemon_threads = True
        self.upstream_thread = threading.Thread(target=self.upstream.serve_forever,
                                               kwargs={"poll_interval": .01}, daemon=True)
        self.upstream_thread.start()
        (self.root / "token").write_text(self.token)
        (self.root / "fake-config.yaml").write_text(
            f'server:\n  port: {self.upstream.server_port}\naccess:\n  api-keys:\n    - {self.upstream_key}\n')
        self.args = argparse.Namespace(token_file=str(self.root / "token"), port=0,
            windows_python=sys.executable, windows_script=str(SCRIPT),
            config=str(self.root / "fake-config.yaml"), request_timeout=3.0,
            audit_dir=str(self.root / "audit"), audit_max_bytes=128 * 1024 * 1024)
        self.server = None
        self.server_thread = None
        self.start_bridge()

    def start_bridge(self):
        def spawn(*args, **kwargs):
            proc = subprocess.Popen(*args, **kwargs)
            self.processes.append(proc)
            return proc
        self.server = bridge.create_server(self.args, spawn_worker=spawn)
        self.server_thread = threading.Thread(target=self.server.serve_forever,
                                             kwargs={"poll_interval": .01}, daemon=True)
        self.server_thread.start()

    def tearDown(self):
        self.release.set()
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join(2)
        self.upstream.shutdown()
        self.upstream.server_close()
        self.upstream_thread.join(2)
        for proc in self.processes:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=2)
        self.tmp.cleanup()

    def request(self, path="/v1/responses", body=b'{ "model":"gpt-6-astra", "reasoning":{"effort":"high"} }',
                extra=(), method="POST"):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=4)
        conn.putrequest(method, path, skip_accept_encoding=True)
        conn.putheader("Authorization", "Bearer " + self.token)
        conn.putheader("Content-Length", str(len(body)))
        for name, value in extra:
            conn.putheader(name, value)
        conn.endheaders(body)
        return conn, conn.getresponse()

    def audit(self):
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            files = list((self.root / "audit").glob("*/execution.json"))
            if files:
                return files[0].parent, json.loads(files[0].read_text())
            time.sleep(.01)
        self.fail("audit did not finish")

    def test_headers_body_auth_replacement_and_private_audit(self):
        body = b'{ "model":"gpt-6-astra", "reasoning":{"effort":"high"}, "input": [] }\n'
        extra = [("User-Agent", "codex_cli_rs/0.155.1"), ("Originator", "codex_cli_rs"),
                 ("Session_id", "fake-session"), ("OpenAI-Beta", "first"), ("OpenAI-Beta", "second"),
                 ("Connection", "X-Hop"), ("X-Hop", "strip-me"),
                 ("Cookie", "client-secret-cookie"), ("X-Private", "private-client-secret")]
        conn, response = self.request(body=body, extra=extra)
        headers = response.getheaders()
        result = response.read()
        conn.close()
        self.assertEqual(response.status, 200)
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        sent = self.seen[0]
        self.assertEqual(sent["body"], body)
        sent_headers = sent["headers"]
        self.assertEqual([v for k, v in sent_headers if k.lower() == "authorization"],
                         ["Bearer " + self.upstream_key])
        self.assertIn(("User-Agent", "codex_cli_rs/0.155.1"), sent_headers)
        self.assertIn(("Originator", "codex_cli_rs"), sent_headers)
        self.assertEqual([v for k, v in sent_headers if k == "OpenAI-Beta"], ["first", "second"])
        self.assertNotIn("x-hop", [k.lower() for k, _ in sent_headers])
        self.assertEqual(dict(sent_headers)["Host"], f"127.0.0.1:{self.upstream.server_port}")
        self.assertEqual(len([v for k, v in headers if k.lower() == "set-cookie"]), 2)
        self.assertNotIn("x-upstream-hop", [k.lower() for k, _ in headers])
        self.assertNotIn("content-length", [k.lower() for k, _ in headers])
        directory, execution = self.audit()
        self.assertEqual(execution["outcome"], "completed")
        self.assertTrue(execution["capture_complete"])
        self.assertEqual((directory / "request.bin").read_bytes(), body)
        self.assertEqual((directory / "response.bin").read_bytes(), result)
        self.assertEqual(execution["response_sha256"], hashlib.sha256(result).hexdigest())
        metadata = "".join(p.read_text() for p in directory.glob("*.json"))
        for secret in [self.token, self.upstream_key, "client-secret-cookie", "private-client-secret",
                       "private-cookie-one", "unrecorded-secret"]:
            self.assertNotIn(secret, metadata)
            self.assertNotIn(secret, json.dumps(self.processes[0].args))
        self.assertEqual(os.stat(directory / "request.bin").st_mode & 0o777, 0o600)
        self.assertEqual(json.loads((directory / "request.json").read_text())["body_sha256"],
                         hashlib.sha256(body).hexdigest())
        self.assertTrue(self.processes[0].stdin.closed)
        self.assertTrue(self.processes[0].stdout.closed)

    def test_sse_is_incremental_exact_dechunked_bytes_without_synthetic_events(self):
        conn, response = self.request("/v1/responses?mode=stream")
        first = response.read(len(self.prefix))
        self.assertEqual(first, self.prefix)
        self.assertFalse(self.release.is_set(), "bridge must not wait for upstream completion")
        self.release.set()
        rest = response.read()
        conn.close()
        self.assertEqual(rest, self.suffix)
        names = [k.lower() for k, _ in response.getheaders()]
        self.assertNotIn("transfer-encoding", names)
        self.assertNotIn("trailer", names)
        directory, execution = self.audit()
        self.assertTrue(execution["capture_complete"])
        self.assertEqual((directory / "response.bin").read_bytes(), self.prefix + self.suffix)

    def test_compact_and_429_retain_actual_upstream_status_headers_and_path(self):
        for path, code in [("/v1/responses/compact?mode=a%20b", 404), ("/v1/responses?mode=rate", 429)]:
            with self.subTest(path=path):
                conn, response = self.request(path)
                data = response.read()
                conn.close()
                self.assertEqual(response.status, code)
                self.assertIn(b'"error"', data)
                self.assertEqual(response.getheader("Retry-After"), "7")
                self.assertEqual(response.getheader("X-Request-ID"), "fake-request-123")
                self.assertEqual(self.seen[-1]["path"], path)

    def test_gzip_representation_is_not_decompressed_or_mislabeled(self):
        conn, response = self.request("/v1/responses?mode=gzip")
        data = response.read()
        conn.close()
        self.assertEqual(response.getheader("Content-Encoding"), "gzip")
        self.assertEqual(data, gzip.compress(b'{"output":[],"model":"gpt-6-astra"}', mtime=0))

    def test_models_query_is_passed_through(self):
        conn, response = self.request("/v1/models?client_version=0.155.1", b"", method="GET")
        response.read()
        conn.close()
        self.assertEqual(self.seen[0]["path"], "/v1/models?client_version=0.155.1")
        self.assertEqual(self.seen[0]["method"], "GET")

    def test_upgrade_is_explicitly_rejected_without_worker(self):
        conn, response = self.request(extra=[("Connection", "Upgrade"), ("Upgrade", "websocket")])
        response.read()
        conn.close()
        self.assertEqual(response.status, 426)
        self.assertEqual(self.processes, [])
        self.assertEqual(self.seen, [])

    def raw(self, extra, body=b""):
        with socket.create_connection(self.server.server_address, timeout=2) as conn:
            conn.sendall(("POST /v1/responses HTTP/1.1\r\nHost: localhost\r\nAuthorization: Bearer " +
                          self.token + "\r\n" + extra + "\r\n").encode() + body)
            return conn.recv(8192)

    def test_ambiguous_request_framing_and_duplicate_auth_are_rejected(self):
        for extra in ["Content-Length: 0\r\nContent-Length: 0\r\n",
                      "Content-Length: 0\r\nTransfer-Encoding: chunked\r\n",
                      "Content-Length: +3\r\n"]:
            self.assertIn(b" 400 ", self.raw(extra))
        self.assertIn(b" 411 ", self.raw(""))
        self.assertIn(b" 401 ", self.raw("Content-Length: 0\r\nAuthorization: Bearer other\r\n"))
        self.assertEqual(self.processes, [])

    def test_slow_drip_body_obeys_absolute_deadline_without_starting_worker(self):
        self.args.request_timeout = .2
        with socket.create_connection(self.server.server_address, timeout=2) as conn:
            conn.sendall(("POST /v1/responses HTTP/1.1\r\nHost: localhost\r\nAuthorization: Bearer " +
                          self.token + "\r\nContent-Length: 100\r\n\r\n").encode())
            def drip():
                for _ in range(20):
                    try:
                        conn.sendall(b"x")
                    except OSError:
                        return
                    time.sleep(.025)
            started = time.monotonic()
            sender = threading.Thread(target=drip, daemon=True)
            sender.start()
            response = conn.recv(8192)
            self.assertIn(b" 408 ", response)
            self.assertLess(time.monotonic() - started, .8)
            sender.join(1)
        self.assertEqual(self.processes, [])

    def test_truncated_upstream_is_not_marked_complete(self):
        conn, response = self.request("/v1/responses?mode=truncated")
        data = response.read()
        conn.close()
        directory, execution = self.audit()
        self.assertEqual(response.status, 200)  # already-sent upstream status is not fabricated
        self.assertEqual(execution["outcome"], "worker_error")
        self.assertFalse(execution["capture_complete"])
        self.assertEqual((directory / "response.bin").read_bytes(), data)

    def test_audit_byte_limit_cancels_and_marks_incomplete(self):
        self.args.audit_max_bytes = 5
        conn, response = self.request()
        response.read()
        conn.close()
        _directory, execution = self.audit()
        self.assertEqual(execution["outcome"], "audit_or_io_error")
        self.assertFalse(execution["capture_complete"])
        self.assertEqual(execution["response_bytes_recorded"], 0)

    def test_nonfinite_timeout_is_rejected_before_listener_creation(self):
        for value in [float("nan"), float("inf"), 0, -1]:
            self.args.request_timeout = value
            with self.assertRaises(ValueError):
                bridge.create_server(self.args)

    def test_server_close_cancels_streaming_worker_and_incomplete_audit(self):
        conn, response = self.request("/v1/responses?mode=stream")
        self.assertEqual(response.read(len(self.prefix)), self.prefix)
        self.server.server_close()
        response.read()
        conn.close()
        _directory, execution = self.audit()
        self.assertEqual(execution["outcome"], "server_shutdown")
        self.assertFalse(execution["capture_complete"])
        self.assertFalse(self.server_thread.is_alive())
        self.assertEqual(self.server.socket.fileno(), -1)
        self.assertEqual(self.server._workers, set())
        self.assertEqual(self.server._connections, set())
        self.assertIsNotNone(self.processes[0].poll())
        self.assertTrue(self.processes[0].stdout.closed)

    def test_server_close_kills_sigterm_resistant_blocked_worker(self):
        ready = self.root / "resistant-ready"
        def resistant(*_args, **kwargs):
            code = ("import signal,time,pathlib\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\n"
                    f"pathlib.Path({str(ready)!r}).touch()\ntime.sleep(60)\n")
            proc = subprocess.Popen([sys.executable, "-u", "-c", code], **kwargs)
            self.processes.append(proc)
            return proc
        self.server.spawn_factory = resistant
        finished = threading.Event()
        def request():
            conn = None
            try:
                conn, response = self.request()
                response.read()
            except (OSError, http.client.HTTPException):
                pass
            finally:
                if conn:
                    conn.close()
                finished.set()
        caller = threading.Thread(target=request, daemon=True)
        caller.start()
        until = time.monotonic() + 2
        while not ready.exists() and time.monotonic() < until:
            time.sleep(.01)
        self.assertTrue(ready.exists())
        self.server.server_close()
        caller.join(2)
        self.assertTrue(finished.is_set())
        self.assertEqual(self.processes[0].returncode, -9)
        self.assertTrue(self.processes[0].stdin.closed)
        _directory, execution = self.audit()
        self.assertEqual(execution["outcome"], "server_shutdown")
        self.assertFalse(execution["capture_complete"])

    def test_shutdown_and_spawn_registration_are_serialized(self):
        entered, release, closed = threading.Event(), threading.Event(), threading.Event()
        def delayed(*args, **kwargs):
            entered.set()
            release.wait(2)
            proc = subprocess.Popen(*args, **kwargs)
            self.processes.append(proc)
            return proc
        self.server.spawn_factory = delayed
        spawned = []
        creator = threading.Thread(target=lambda: spawned.append(self.server.start_worker(
            [sys.executable, "-u", "-c", "import time;time.sleep(60)"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)), daemon=True)
        creator.start()
        self.assertTrue(entered.wait(1))
        closer = threading.Thread(target=lambda: (self.server.server_close(), closed.set()), daemon=True)
        closer.start()
        self.assertFalse(closed.wait(.05))
        release.set()
        creator.join(2)
        closer.join(3)
        self.assertTrue(closed.is_set())
        self.assertIsNotNone(spawned[0].poll())
        self.assertTrue(spawned[0].stdout.closed)
        with self.assertRaises(bridge.BridgeClosing):
            self.server.start_worker([sys.executable, "-c", "pass"])
        self.assertEqual(len(self.processes), 1)

    def test_cli_sigint_and_sigterm_finalize_inflight_audits_and_reap_workers(self):
        for signum in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=signum):
                audit_root = self.root / f"cli-audit-{signum}"
                proc = subprocess.Popen([sys.executable, "-u", str(SCRIPT), "--windows-python", sys.executable,
                    "--windows-script", str(SCRIPT), "--config", self.args.config,
                    "--token-file", self.args.token_file, "--port", "0", "--request-timeout", "5",
                    "--audit-dir", str(audit_root)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                conn = None
                try:
                    self.assertTrue(select.select([proc.stdout], [], [], 3)[0], "listener failed to start")
                    address = json.loads(proc.stdout.readline())
                    conn = http.client.HTTPConnection("127.0.0.1", address["port"], timeout=3)
                    conn.request("POST", "/v1/responses?mode=stream", body=b"{}",
                                 headers={"Authorization": "Bearer " + self.token})
                    response = conn.getresponse()
                    self.assertEqual(response.read(len(self.prefix)), self.prefix)
                    proc.send_signal(signum)
                    self.assertEqual(proc.wait(timeout=3), 128 + signum)
                    executions = list(audit_root.glob("*/execution.json"))
                    self.assertEqual(len(executions), 1)
                    execution = json.loads(executions[0].read_text())
                    self.assertEqual(execution["outcome"], "server_shutdown")
                    self.assertFalse(execution["capture_complete"])
                    self.assertIsNotNone(execution["worker_exit_code"])
                    with self.assertRaises(ProcessLookupError):
                        os.kill(execution["worker_pid"], 0)
                    self.assertNotIn(self.token.encode(), proc.stderr.read())
                finally:
                    if conn:
                        conn.close()
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait(timeout=2)
                    proc.stdout.close()
                    proc.stderr.close()


@unittest.skipUnless(sys.platform == "linux", "pipe selectors run in Linux/WSL")
class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.server, self.client = socket.socketpair()
        self.processes, self.headers, self.chunks = [], [], []

    def tearDown(self):
        self.server.close()
        self.client.close()
        for proc in self.processes:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=2)

    def spawn(self, code):
        proc = subprocess.Popen([sys.executable, "-u", "-c", code], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        self.processes.append(proc)
        return proc

    def relay(self, proc, timeout=.25, payload=None):
        bridge.relay_worker(proc, payload or {"body": ""}, self.server,
                            self.headers.append, self.chunks.append, timeout_s=timeout,
                            poll_s=.02, cleanup_grace_s=.1)

    def assert_reaped(self, proc):
        self.assertIsNotNone(proc.poll())
        self.assertTrue(proc.stdin.closed)
        self.assertTrue(proc.stdout.closed)

    def test_silent_and_partial_metadata_workers_obey_deadline(self):
        for code in ["import time;time.sleep(60)",
                     "import sys,time;sys.stdout.write('{');sys.stdout.flush();time.sleep(60)"]:
            proc = self.spawn(code)
            with self.assertRaises(bridge.RequestDeadlineExceeded):
                self.relay(proc)
            self.assert_reaped(proc)

    def test_continuous_sse_does_not_extend_deadline(self):
        proc = self.spawn("import sys,time,json\nsys.stdin.buffer.readline()\n"
                          "print(json.dumps({'status':200,'headers':[['Content-Type','text/event-stream']]}),flush=True)\n"
                          "while True:\n sys.stdout.write('data: x\\n\\n');sys.stdout.flush();time.sleep(.005)\n")
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertTrue(self.chunks)
        self.assert_reaped(proc)

    def test_caller_backpressure_cannot_block_worker_cleanup(self):
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        proc = self.spawn("import sys,json\nsys.stdin.buffer.readline()\n"
                          "print(json.dumps({'status':200,'headers':[]}),flush=True)\n"
                          "while True:\n sys.stdout.buffer.write(b'x'*65536);sys.stdout.buffer.flush()\n")
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            bridge.relay_worker(proc, {"body": ""}, self.server, self.headers.append,
                                self.server.sendall, timeout_s=2, poll_s=.02, cleanup_grace_s=.1)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assert_reaped(proc)

    def test_disconnect_before_and_during_response_reaps_worker(self):
        for emit in [False, True]:
            if self.client.fileno() == -1:
                self.server.close()
                self.server, self.client = socket.socketpair()
            code = "import time,sys,json\nsys.stdin.buffer.readline()\n"
            if emit:
                code += "print(json.dumps({'status':200,'headers':[]}),flush=True)\nprint('data: partial',flush=True)\n"
            proc = self.spawn(code + "time.sleep(60)")
            closer = threading.Timer(.12, self.client.close)
            closer.start()
            try:
                with self.assertRaises(bridge.ClientDisconnected):
                    self.relay(proc, timeout=5)
            finally:
                closer.join()
            self.assert_reaped(proc)

    def test_pipelined_extra_bytes_cancel_instead_of_hiding_disconnect(self):
        proc = self.spawn("import time;time.sleep(60)")
        self.client.sendall(b"GET /next HTTP/1.1\r\n")
        with self.assertRaises(bridge.ClientDisconnected):
            self.relay(proc)
        self.assert_reaped(proc)

    def test_blocked_stdin_and_ignored_sigterm_are_bounded(self):
        proc = self.spawn("import time;time.sleep(60)")
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc, payload={"body": "x" * (4 * 1024 * 1024)})
        self.assert_reaped(proc)
        proc = self.spawn("import signal,time,sys\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\n"
                          "sys.stdout.write('{');sys.stdout.flush();time.sleep(60)")
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertEqual(proc.returncode, -9)
        self.assert_reaped(proc)

    def test_invalid_or_oversized_metadata_fails_and_reaps(self):
        for payload in [{"status": True, "headers": []}, {"status": 101, "headers": []},
                        {"status": 200, "headers": [["X-Test", "a\r\nInjected: b"]]},
                        {"status": 200, "headers": [["X-Large", "x" * 70000]]}]:
            proc = self.spawn("import sys,json\nsys.stdin.buffer.readline()\n" +
                              f"print({json.dumps(payload)!r},flush=True)\n")
            with self.assertRaises(bridge.WorkerProtocolError):
                self.relay(proc, timeout=2)
            self.assert_reaped(proc)

    def test_nonzero_worker_exit_after_header_is_not_success(self):
        proc = self.spawn("import sys,json\nsys.stdin.buffer.readline()\n"
                          "print(json.dumps({'status':200,'headers':[]}),flush=True)\n"
                          "print('partial',flush=True)\nsys.exit(3)")
        with self.assertRaises(bridge.WorkerProtocolError):
            self.relay(proc, timeout=2)
        self.assert_reaped(proc)


if __name__ == "__main__":
    unittest.main()
