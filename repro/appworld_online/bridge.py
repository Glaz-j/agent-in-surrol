"""Host-clock IPC and a PyRUA toolkit backed by one persistent AppWorld worker."""
from __future__ import annotations

import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

import repro.code_as_action  # Adds the unchanged upstream runtime to sys.path.
from pyrualean.arms import ArmResult

ROOT = Path(__file__).resolve().parents[2]


def worker_environment():
    # The execution child does not need the controller's API credentials.
    result = {key: os.environ[key] for key in ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")
              if key in os.environ}
    result["PYTHONPATH"] = str(ROOT)
    result["PYTHONUNBUFFERED"] = "1"
    return result


class WorldBridge:
    def __init__(self, *, python, root, task_id, experiment, split, out, cell_timeout=30):
        self.out, self.root = Path(out), Path(root)
        self.cell_timeout = cell_timeout
        self.command = [str(python), "-m", "repro.appworld_online.worker", "--root", str(root),
                        "--task-id", task_id, "--experiment", experiment, "--split", split,
                        "--cell-timeout", str(cell_timeout)]
        self._stderr = (self.out / "worker.stderr").open("wb")
        self.process = subprocess.Popen(self.command, cwd=self.root, env=worker_environment(),
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self._stderr, text=True, encoding="utf-8")
        self.lines = queue.Queue()
        self.sequence = 0
        self.terminated = False
        self.failed = False

        def reader():
            try:
                for line in self.process.stdout:
                    self.lines.put(line)
            finally:
                self.lines.put(None)

        self.thread = threading.Thread(target=reader, daemon=True)
        self.thread.start()
        try:
            self.initial = self._receive(0, 90)
        except BaseException:
            self.terminate()
            self._stderr.close()
            raise

    def _receive(self, expected_id, timeout):
        try:
            line = self.lines.get(timeout=timeout)
            if line is None:
                raise RuntimeError("AppWorld worker ended before its response")
            value = json.loads(line)
            if value.get("id") != expected_id or value.get("ok") is not True:
                raise RuntimeError("AppWorld worker response contract failed")
            return value
        except BaseException:
            self.failed = True
            self.terminate()
            raise

    def request(self, command, code=""):
        if self.terminated or self.process.poll() is not None:
            raise RuntimeError("AppWorld worker is not running")
        self.sequence += 1
        request = {"id": self.sequence, "command": command, "code": code}
        started = time.perf_counter()
        with (self.out / "worker-rpc.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"request": request}) + "\n")
        try:
            self.process.stdin.write(json.dumps(request) + "\n")
            self.process.stdin.flush()
            reply = self._receive(self.sequence, self.cell_timeout + 15)
        except BaseException:
            self.failed = True
            self.terminate()
            raise
        reply["host_round_trip_s"] = time.perf_counter() - started
        with (self.out / "worker-rpc.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps({"response": reply}, ensure_ascii=False) + "\n")
        return reply

    def terminate(self):
        self.terminated = True
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)

    def close(self):
        try:
            if not self.terminated and self.process.poll() is None:
                self.request("close")
                self.process.stdin.close()
                self.process.wait(timeout=5)
                if self.process.returncode:
                    raise RuntimeError("AppWorld close failed")
        finally:
            self.terminate()
            self._stderr.close()

    def evaluate(self):
        if self.process.poll() is None:
            raise RuntimeError("External scoring requires a closed execution worker")
        path = self.out / "external-score.json"
        with (self.out / "scorer.stderr").open("wb") as log:
            subprocess.run(self.command + ["--phase", "score", "--score-output", str(path)],
                           cwd=self.root, env=worker_environment(), stdout=log, stderr=log,
                           timeout=90, check=True)
        return json.loads(path.read_bytes())


class AppWorldToolkit:
    def __init__(self, bridge):
        self.bridge = bridge
        self.finish = None
        self.turns = []
        self.turn_budget_exhausted = False
        self.task_declared_complete = False
        self.stopped = False
        self.deadline_hit = False
        self.infrastructure_failed = False
        self.robo = self  # Runtime's small lifecycle interface; no robot is simulated.

    def _reported_success(self):
        # No evaluator signal is available while the agent runs. This means
        # "no reported success", not a claim that the task is currently wrong.
        return False

    def stop(self):
        self.deadline_hit = True
        self.stopped = True
        self.bridge.terminate()

    def get_tools_spec(self):
        return [
            {"name": "python", "description": "Execute Python in the persistent AppWorld session. "
             "Use apis for all application operations and print observations. Returns execution "
             "output or errors; side effects before an error remain in effect.",
             "input_schema": {"type": "object", "properties": {"code": {"type": "string"}},
                              "required": ["code"]}},
            {"name": "finish", "description": "End the agent episode with a status and short summary. "
             "This does not execute an application action or determine external task correctness.",
             "input_schema": {"type": "object", "properties": {
                 "status": {"type": "string", "enum": ["success", "failure", "stuck"]},
                 "summary": {"type": "string"}}, "required": ["status", "summary"]}},
        ]

    def execute_tool(self, name, arguments):
        started = time.perf_counter()
        if self.finish is not None:
            result = {"error": "Episode already finished; no further tool execution"}
        elif name == "finish":
            if arguments.get("status") not in ("success", "failure", "stuck") or not isinstance(arguments.get("summary"), str):
                result = {"error": "finish requires status and summary"}
            else:
                self.finish = {"status": arguments["status"], "summary": arguments["summary"]}
                result = {"ok": True, **self.finish}
        elif name != "python" or not isinstance(arguments.get("code"), str):
            result = {"error": "Expected python(code) or finish(status, summary)"}
        elif self.stopped or self.task_declared_complete:
            result = {"error": "Execution has ended; call finish with your status and summary"}
        else:
            try:
                response = self.bridge.request("execute", arguments["code"])
                self.task_declared_complete = response["task_declared_complete"]
                output = response["output"]
                result = {"output": output, "task_declared_complete": self.task_declared_complete}
                if output.startswith("Execution failed. Traceback:"):
                    result["error"] = "Python or application execution error; see output"
            except Exception as exc:
                self.infrastructure_failed = not self.deadline_hit
                self.stopped = True
                result = {"error": "Execution worker unavailable: " + type(exc).__name__}
        self.turns.append({"index": len(self.turns), "tool": name, "arguments": arguments,
                           "result": result, "elapsed_s": time.perf_counter() - started})
        return ArmResult(result)
