"""Linux/WSL transport lifecycle tests. Fake workers never contact a model."""
import importlib.util
import json
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "wsl_proxy_bridge", Path(__file__).resolve().parents[1] / "scripts" / "wsl_proxy_bridge.py"
)
bridge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bridge)


@unittest.skipUnless(sys.platform == "linux", "bridge server runs under Linux/WSL")
class ProxyLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.server, self.client = socket.socketpair()
        self.headers = []
        self.chunks = []
        self.processes = []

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
        bridge.relay_worker(proc, payload or {"method": "POST", "path": "/v1/chat/completions", "body": ""},
                            self.server, self.headers.append, self.chunks.append,
                            timeout_s=timeout, poll_s=.02, cleanup_grace_s=.1)

    def assert_reaped(self, proc):
        self.assertIsNotNone(proc.poll())
        self.assertTrue(proc.stdin.closed)
        self.assertTrue(proc.stdout.closed)

    def test_completed_response_is_forwarded_without_rewriting(self):
        expected = b'{"choices":[{"message":{"content":"ok"}}]}'
        proc = self.spawn(
            "import sys,json\nrequest=json.loads(sys.stdin.buffer.readline())\n"
            "print(json.dumps({'status':200,'content_type':'application/json'}),flush=True)\n"
            f"sys.stdout.buffer.write({expected!r});sys.stdout.buffer.flush()\n"
        )
        self.relay(proc, timeout=2)
        self.assertEqual(self.headers, [{"status": 200, "content_type": "application/json"}])
        self.assertEqual(b"".join(self.chunks), expected)
        self.assert_reaped(proc)

    def test_no_output_times_out_and_worker_is_reaped(self):
        proc = self.spawn("import time; time.sleep(60)")
        started = time.monotonic()
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assert_reaped(proc)

    def test_partial_metadata_line_cannot_block_deadline(self):
        proc = self.spawn("import sys,time; sys.stdout.write('{'); sys.stdout.flush(); time.sleep(60)")
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertEqual(self.headers, [])
        self.assert_reaped(proc)

    def test_continuous_output_does_not_extend_total_deadline(self):
        proc = self.spawn(
            "import sys,time\nsys.stdin.buffer.readline()\n"
            "print('{\"status\":200,\"content_type\":\"text/event-stream\"}',flush=True)\n"
            "while True:\n sys.stdout.write('data: x\\n\\n');sys.stdout.flush();time.sleep(.005)\n"
        )
        started = time.monotonic()
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertTrue(self.chunks)
        self.assertLess(time.monotonic() - started, 1.5)
        self.assert_reaped(proc)

    def test_client_disconnect_cancels_wait_for_first_response(self):
        proc = self.spawn("import time; time.sleep(60)")
        closer = threading.Timer(.08, self.client.close)
        closer.start()
        started = time.monotonic()
        try:
            with self.assertRaises(bridge.ClientDisconnected):
                self.relay(proc, timeout=5)
        finally:
            closer.join()
        self.assertLess(time.monotonic() - started, 1)
        self.assert_reaped(proc)

    def test_client_disconnect_cancels_streaming_response(self):
        proc = self.spawn(
            "import sys,time\nsys.stdin.buffer.readline()\n"
            "print('{\"status\":200,\"content_type\":\"application/json\"}',flush=True)\n"
            "while True:\n sys.stdout.write('.');sys.stdout.flush();time.sleep(.005)\n"
        )
        closer = threading.Timer(.12, self.client.close)
        closer.start()
        try:
            with self.assertRaises(bridge.ClientDisconnected):
                self.relay(proc, timeout=5)
        finally:
            closer.join()
        self.assertTrue(self.headers)
        self.assert_reaped(proc)

    def test_unread_large_request_pipe_also_obeys_deadline(self):
        proc = self.spawn("import time; time.sleep(60)")
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc, payload={"body": "a" * (4 * 1024 * 1024)})
        self.assert_reaped(proc)

    def test_worker_ignoring_sigterm_is_killed_and_reaped(self):
        proc = self.spawn(
            "import signal,time,sys\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\n"
            "sys.stdout.write('{');sys.stdout.flush()\ntime.sleep(60)\n"
        )
        with self.assertRaises(bridge.RequestDeadlineExceeded):
            self.relay(proc)
        self.assertEqual(proc.returncode, -9)
        self.assert_reaped(proc)


if __name__ == "__main__":
    unittest.main()
