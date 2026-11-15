import ast
import unittest

from repro.program_learning.artifacts import ROOT, read, validate_program
from repro.recovery_native_sources.registry import registered
from repro.recovery_grasp_repair.compiler import application
from repro.recovery_grasp_repair.baseline import BODY, MONITOR
from scripts.run_fresh_source_replay import MAPPING


class GraspRepairCompiler(unittest.TestCase):
    def test_only_two_function_bodies_change_and_native_checker_accepts(self):
        parent = read(ROOT/'runs/recovery-fresh-source-replay-v1-20261116/parents/0.json')
        base = read(ROOT/'results/recovery-fresh-source-controls-v1-20261116/applications/100-NeedlePick-xy.json')
        with registered(MAPPING):
            changed = application(parent, base, {'kind': 'unit_test'}, body=BODY, monitor=MONITOR)
            validate_program(changed['program'], verify_native=True)
        before = base['program']['candidate']['cells']; after = changed['program']['candidate']['cells']
        self.assertEqual(before[1:], after[1:])
        a = ast.parse(before[0]['code']); b = ast.parse(after[0]['code'])
        old = {n.name: n for n in a.body if isinstance(n, ast.FunctionDef)}
        for n in b.body:
            if isinstance(n, ast.FunctionDef) and n.name in ('pl_monitor', 'pl_repair'):
                self.assertEqual(ast.dump(n.args), ast.dump(old[n.name].args))
                n.body = old[n.name].body
        self.assertEqual(ast.dump(a), ast.dump(b))
        self.assertEqual(base['binding_policy'], changed['binding_policy'])
        self.assertEqual(base['program']['max_episode_steps'], changed['program']['max_episode_steps'])

    def test_identity_monitor_and_private_body_are_rejected(self):
        with self.assertRaises(ValueError):
            application({}, {}, {}, body=BODY, monitor='state.seed == 4100')
        with self.assertRaises(ValueError):
            application({}, {}, {}, body='robo._backend.close()\nreturn result', monitor='True')


if __name__ == '__main__': unittest.main()
