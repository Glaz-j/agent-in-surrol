"""Real subprocess tests; no model calls or simulator episodes."""
import os
import signal
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from repro.paired.process_watchdog import run_process


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_completed_child_preserves_output_and_result_file(self):
        sentinel = self.root / "result.json"
        sentinel.write_text('{"untouched":true}')
        result = run_process([sys.executable, "-c", "print('complete'); raise SystemExit(7)"],
                             self.root, self.root / "child.log", 3)
        self.assertFalse(result["timed_out"])
        self.assertEqual(result["exit_code"], 7)
        self.assertIn("complete", (self.root / "child.log").read_text())
        self.assertEqual(sentinel.read_text(), '{"untouched":true}')

    @unittest.skipUnless(os.name == "posix", "process group checks target the WSL production host")
    def test_actual_native_python_cell_infinite_loop_is_stopped_and_reaped(self):
        prototype = str(Path(__file__).resolve().parent)
        workspace = self.root / "workspace"
        source = (
            f"import sys,os\nfrom pathlib import Path\nsys.path.insert(0,{prototype!r})\n"
            "from test_paired_runtime import FakeRobot\nfrom pyrualean.arms import ArmToolkit\n"
            f"workspace=Path({str(workspace)!r});workspace.mkdir()\nos.chdir(workspace)\n"
            "kit=ArmToolkit(FakeRobot(),arm='cells',workspace=workspace,images='none')\n"
            "kit.execute_tool('python',{'code':\"open('entered.txt','w').write('started')\\nwhile True:\\n    pass\"})\n"
        )
        result = run_process([sys.executable, "-c", source], self.root, self.root / "loop.log", 2)
        self.assertTrue((workspace / "entered.txt").exists(), "test must reach the native Python cell")
        self.assertTrue(result["timed_out"])
        self.assertLess(result["wall_s"], 3)
        with self.assertRaises(ProcessLookupError):
            os.kill(result["pid"], 0)

    @unittest.skipUnless(os.name == "posix", "SIGTERM/SIGKILL are POSIX process semantics")
    def test_worker_ignoring_termination_is_force_killed_and_reaped(self):
        ready = self.root / "ready"
        source = (
            "import signal\nfrom pathlib import Path\n"
            "signal.signal(signal.SIGTERM,signal.SIG_IGN)\n"
            f"Path({str(ready)!r}).write_text('ready')\n"
            "while True:\n    pass\n"
        )
        result = run_process([sys.executable, "-c", source], self.root, self.root / "ignored.log", .3)
        self.assertTrue(ready.exists())
        self.assertTrue(result["timed_out"])
        self.assertEqual(result["exit_code"], -signal.SIGKILL)
        with self.assertRaises(ProcessLookupError):
            os.kill(result["pid"], 0)

    def test_old_attempt_log_is_never_overwritten(self):
        log = self.root / "prior.log"
        log.write_text("prior")
        with self.assertRaises(FileExistsError):
            run_process([sys.executable, "-c", "print('new')"], self.root, log, 1)
        self.assertEqual(log.read_text(), "prior")


if __name__ == "__main__":
    unittest.main()
