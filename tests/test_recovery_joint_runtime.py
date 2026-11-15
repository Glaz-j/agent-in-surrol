import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint.applicability import predict
from scripts.check_recovery_joint_runtime import synthetic_fixture


class RuntimeFixtureTests(unittest.TestCase):
    def test_synthetic_fixture_is_marked_and_covers_real_checkpoint_predictions(self):
        fixture = synthetic_fixture()
        self.assertTrue(fixture['synthetic'])
        self.assertEqual(fixture['model']['tree']['feature'], 0)
        controls = ROOT/'runs/recovery-checkpoint-coverage-v1-20261115/controls.json'
        if controls.exists():
            count = 0
            for entry in read(controls).values():
                for point in entry['checkpoints']:
                    if point['allowed']:
                        prediction = predict(fixture['model'], point['features'])
                        self.assertTrue(prediction['supported'])
                        self.assertEqual(prediction['intervene'], not point['features'][0])
                        count += 1
            self.assertEqual(count, 39)


if __name__ == '__main__':
    unittest.main()
