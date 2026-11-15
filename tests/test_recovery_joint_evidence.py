import copy
import unittest

from repro.recovery_joint.compiler import body_digest
from repro.recovery_joint.evidence import training_contract


class TrainingContractTests(unittest.TestCase):
    def app(self):
        return {'joint_recovery': {'body_sha256': body_digest('return result'),
                                   'fixed_monitor': 'True', 'applicability_sha256': None},
                'program': {'candidate': {'cells': [{'code': 'def pl_monitor(*args):\n    return bool(True)'}]}}}

    def test_old_guard_cannot_be_relabelled_as_unconditional_training(self):
        app = self.app()
        self.assertEqual(training_contract(app, 'return result'), body_digest('return result'))
        app['program']['candidate']['cells'][0]['code'] = 'def pl_monitor(*args):\n    return bool(not result.reached)'
        with self.assertRaises(ValueError):
            training_contract(app, 'return result')

    def test_changed_body_or_learned_gate_cannot_reuse_old_labels(self):
        app = self.app()
        with self.assertRaises(ValueError):
            training_contract(app, 'state = robo.state(arm=arm)\nreturn result')
        changed = copy.deepcopy(app)
        changed['joint_recovery']['applicability_sha256'] = 'a'*64
        with self.assertRaises(ValueError):
            training_contract(changed, 'return result')


if __name__ == '__main__':
    unittest.main()
