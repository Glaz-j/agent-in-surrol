"""Exercise the complete worker setup against the installed native host module."""
import contextlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.test_interruptible_motion import Robot


class WorkerWiringTests(unittest.TestCase):
    def test_worker_installs_and_restores_actual_host_factory(self):
        from repro.recovery_interruptible_motion_v2 import episode
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/'attempt'
            job = {'program': {'source': 0, 'bundle_path': 'unused'}, 'policy': None,
                'budget_path': 'unused', 'budget_limits': {}, 'budget_owner': 'test',
                'out': str(out), 'case': {}, 'implementation': {}, 'scenario_parameters': {}}
            def native_stub(*args, **kwargs):
                out.mkdir()
                robot = episode.host.robot_cls_for('test')(None)
                result = robot.move_to([9, 0, 0], -1, max_steps=5)
                self.assertEqual([c['max_steps'] for c in robot.calls], [2, 2, 1])
                self.assertEqual(result.steps_used, 5)
                self.assertTrue((out/'segmentation/events.jsonl').exists())
                return {'id': 'mock', 'status': 'completed', 'success': False, 'env_steps': 5, 'error': None}
            factory = lambda task: lambda backend: Robot()
            with patch.object(episode, 'read', return_value=job), \
                    patch.object(episode, 'BudgetLedger'), \
                    patch.object(episode, 'registered', return_value=contextlib.nullcontext()), \
                    patch.object(episode.host, 'robot_cls_for', factory), \
                    patch.object(episode.native, 'execute', side_effect=native_stub), \
                    patch('sys.argv', ['worker', '--job', 'mock.json']):
                self.assertEqual(episode.main(), 0)
                self.assertIs(episode.host.robot_cls_for, factory)


if __name__ == '__main__':
    unittest.main()
