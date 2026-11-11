import unittest
from repro.recovery.contract import helper_code, StepGuard, RecoveryStepLimit


class RecoveryContractTests(unittest.TestCase):
    def test_plain_helper_only(self):
        self.assertIn("recover",helper_code({"cells":[{"code":"def recover(ctx):\n    return\n"}]}))
        for code in ("def recover(ctx):\n    pass\nrecover({})", "def recover(robo):\n    pass",
                     "def recover(ctx=robo.state()):\n    pass", "@robo.state()\ndef recover(ctx):\n    pass"):
            with self.assertRaises(ValueError):
                helper_code({"cells":[{"code":code}]})

    def test_guard_does_not_advance_over_budget_and_restores_on_error(self):
        class Backend:
            count = 17
            def env_steps(self): return self.count
            def _step(self, action): self.count += 1
        backend = Backend()
        original = backend._step
        with self.assertRaises(RecoveryStepLimit):
            with StepGuard(backend,2) as guard:
                for i in range(3):
                    backend._step(None)
        self.assertEqual(backend.count,19)
        self.assertTrue(guard.exceeded)
        self.assertEqual(backend._step,original)
        backend._step(None)
        self.assertEqual(backend.count,20)


if __name__ == "__main__":
    unittest.main()
