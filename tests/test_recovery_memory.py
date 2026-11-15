import ast
import contextlib
import io
import json
from types import SimpleNamespace
import unittest

import numpy as np

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_rebinding.compiler import plan
from repro.recovery_memory.compiler import shadow_block, checked_slice, application


class ShadowBindingTests(unittest.TestCase):
    def test_binding_commit_preserves_an_unselected_reference_height(self):
        source = ast.parse('s=robo.state()\ng=np.array(s.grasp_point)\nhigh=g[2]+3*u').body
        instrumented = ast.parse('s=pl_observe()\ng=np.array(s.grasp_point)\nhigh=g[2]+3*u').body
        def state(z):
            return SimpleNamespace(step=10, steps_left=40, arm=0, n_arms=1, holding=False,
                tip_pos=(0,0,0), tip_euler=(0,0,0), jaw_opening=1., object_pos=(0,0,z),
                object_yaw=0., grasp_point=(0,0,z), desired_goal=(1,0,0), place_point=(1,0,0))
        queries = []
        for selected, expected_g, expected_high in (([], 1., 1.15), (['g'], 2., 1.15), (['g','high','s'], 2., 2.15)):
            block, _ = shadow_block(source, instrumented, [0,1,2], selected, 3)
            scope = {'s': state(1.), 'g': np.array([0.,0.,1.]), 'high': 1.15, 'u': .05, 'np': np,
                     'json': json, 'pl_observe': lambda: (queries.append(1) or state(2.))}
            with contextlib.redirect_stdout(io.StringIO()) as output:
                exec(compile(ast.fix_missing_locations(ast.Module(body=block, type_ignores=[])), '<memory>', 'exec'), scope)
            event = json.loads(output.getvalue().split(' ', 1)[1])
            for name in event['before']:
                self.assertEqual(event['after'][name], event['fresh' if name in selected else 'before'][name])
            self.assertEqual(scope['g'][2], expected_g)
            self.assertAlmostEqual(scope['high'], expected_high)
        self.assertEqual(len(queries), 3)

    def test_external_alias_and_uninitialized_index_write_are_rejected(self):
        for code in ('s=robo.state()\ng=np.asarray(external)\ng[0]=s.grasp_point[0]',
                     's=robo.state()\ng[0]=s.grasp_point[0]',
                     's=robo.state()\ng=np.array(external,copy=False)\ng[0]=s.grasp_point[0]'):
            nodes = ast.parse(code).body
            with self.assertRaises(ValueError): checked_slice(nodes, list(range(len(nodes))))

    def test_three_real_parents_compile_empty_and_full_commits(self):
        root = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
        base = read(root/'base.json')
        ref = {'path': 'docs/recovery-memory-interface-v1.md', 'sha256': 'a'*64}
        for pid in range(3):
            parent = read(root/'parents'/f'{pid}.json')
            p = plan(parent['responses'])
            available = [m for m in p['motions'] if m['recipes']]
            fingerprints = []
            for full in (False, True):
                edits = [{'statement': m['statement'], 'selected_roots': m['refreshed_bindings'] if full else []} for m in available]
                app = application(parent, base, ref, edits)
                fingerprints.append(app['memory_interventions']['source_statements_sha256'])
                self.assertEqual(app['program']['max_episode_steps'], parent['max_episode_steps'])
                self.assertEqual(app['memory_interventions']['blocks'][0]['selected_roots'], edits[0]['selected_roots'])
            self.assertEqual(fingerprints[0], fingerprints[1])


if __name__ == '__main__': unittest.main()
