import ast
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_joint_state.compiler import application, sites
from repro.recovery_rebinding.compiler import plan


class JointStateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
        cls.parents = [read(root/'parents'/f'{i}.json') for i in range(3)]
        cls.base = read(root/'base.json')
        cls.ref = {'path': 'docs/recovery-joint-state-interface-v1.md', 'sha256': 'a'*64}

    def test_bimanual_motion_is_not_counted_as_single_arm_checkpoint(self):
        parent = self.parents[2]
        motions = plan(parent['responses'])['motions']
        self.assertEqual(motions[0]['method'], 'move_to_both')
        eligible = sites(parent)
        self.assertEqual(eligible[0]['checkpoint'], 0)
        self.assertNotEqual(eligible[0]['statement'], motions[0]['statement'])
        with self.assertRaises(ValueError):
            application(parent, self.base, self.ref, statement=motions[0]['statement'])

    def test_four_treatments_preserve_transport_and_only_one_binding_site_changes(self):
        for parent in self.parents:
            site = sites(parent)[0]
            apps = {}
            for commit in (False, True):
                for physical in (False, True):
                    apps[commit, physical] = application(parent, self.base, self.ref,
                        statement=site['statement'], selected_roots=site['refreshed_bindings'] if commit else [],
                        body=self.base['pair']['repair_body'] if physical else None)
            self.assertEqual(len({a['joint_state_probe']['transport_sha256'] for a in apps.values()}), 1)
            self.assertEqual(len({a['joint_state_probe']['source_statements_sha256'] for a in apps.values()}), 1)
            for commit in (False, True):
                self.assertEqual(apps[commit, False]['program']['candidate']['cells'][1:],
                                 apps[commit, True]['program']['candidate']['cells'][1:])
            for (commit, physical), app in apps.items():
                self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
                modified = [b['statement'] for b in app['memory_interventions']['blocks'] if b['selected_roots']]
                self.assertEqual(modified, [site['statement']] if commit else [])
                self.assertEqual(app['joint_state_probe']['checkpoint'], site['checkpoint'])
                # Every pre-commit event precedes any corresponding original-root
                # assignment and the later post-commit record, even across cells.
                expected = iter(app['memory_interventions']['blocks'])
                pending = None
                for cell in app['program']['candidate']['cells'][1:]:
                    for node in ast.parse(cell['code']).body:
                        code = ast.unparse(node)
                        if code.startswith("print('JOINT_STATE_SITE '"):
                            self.assertIsNone(pending)
                            pending = next(expected)
                            continue
                        if code.startswith("print('MEMORY_PATCH_EVENT '") or code.startswith('print("MEMORY_PATCH_EVENT '):
                            self.assertIsNotNone(pending)
                            pending = None
                            continue
                        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Name) and node.value.id.startswith('pl_memory_shadow_'):
                            self.assertIsNotNone(pending)
                            self.assertIn(node.targets[0].id, pending['selected_roots'])
                self.assertIsNone(pending)
                self.assertIsNone(next(expected, None))

    def test_reference_cannot_silently_apply_a_probe_and_body_cannot_write_source(self):
        parent = self.parents[0]
        for args in ({'selected_roots': ['g']}, {'body': 'return result'},
                     {'prefix_policy': 'none', 'suffix_policy': 'simple'}):
            with self.assertRaises(ValueError): application(parent, self.base, self.ref, **args)
        with self.assertRaises(ValueError):
            application(parent, self.base, self.ref, statement=sites(parent)[0]['statement'],
                        body='g[0] = 1\nreturn result')


if __name__ == '__main__': unittest.main()
