import contextlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_motion_progress_replay import TraceStub, ProgressReplayTests
from tests.test_motion_progress import StalledRobot
from repro.recovery_yield_only.control import YieldOnlyMotion
from repro.recovery_yield_only.analysis import replay
from repro.recovery_yield_only.episode import qualified


class NativeYieldTests(unittest.TestCase):
    def test_native_decisions_replay_with_real_retries(self):
        robot = TraceStub()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'journal'; YieldOnlyMotion(robot, out)
            robot.state()
            robot.move_to([1., 0., 0.], -1, max_steps=8)
            robot.move_to([1., 0., 0.], -1, max_steps=6)
            recorded = [json.loads(s) for s in (out/'events.jsonl').read_text().splitlines()]
        result = replay(json.loads(json.dumps(robot.trace)), recorded)
        self.assertEqual((result['paid_probes'], result['holding_stagnation_stops'],
            result['zero_step_repeated_target_returns']), (2, 2, 0))

    def test_parent_suppression_evidence_is_rejected(self):
        trace, recorded = ProgressReplayTests().evidence()
        with self.assertRaises(ValueError):
            replay(trace, recorded)

    def test_installed_native_host_uses_ablation(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'attempt'
            job = {'program': {'source': 0, 'bundle_path': 'unused'}, 'policy': None,
                'budget_path': 'unused', 'budget_limits': {}, 'budget_owner': 'test',
                'out': str(out), 'case': {}, 'implementation': {}, 'scenario_parameters': {}}
            def execute(*args, **kwargs):
                out.mkdir()
                robot = qualified.host.robot_cls_for('test')(None)
                robot.move_to([1, 0, 0], -1, max_steps=8)
                result = robot.move_to([1, 0, 0], -1, max_steps=6)
                self.assertEqual((result.steps_used, robot.steps, robot.queries), (2, 4, 2))
                return {'id': 'mock', 'status': 'completed', 'success': False, 'env_steps': 4, 'error': None}
            factory = lambda task: lambda backend: StalledRobot()
            with patch.object(qualified, 'SegmentedMotion', YieldOnlyMotion), \
                    patch.object(qualified, 'read', return_value=job), \
                    patch.object(qualified, 'BudgetLedger'), \
                    patch.object(qualified, 'registered', return_value=contextlib.nullcontext()), \
                    patch.object(qualified.host, 'robot_cls_for', factory), \
                    patch.object(qualified.native, 'execute', side_effect=execute), \
                    patch('sys.argv', ['worker', '--job', 'mock.json']):
                self.assertEqual(qualified.main(), 0)
                self.assertIs(qualified.host.robot_cls_for, factory)


if __name__ == '__main__':
    unittest.main()
