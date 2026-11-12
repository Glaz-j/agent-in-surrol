import contextlib
import copy
import io
import unittest
from types import SimpleNamespace

import numpy as np
from repro.skill_groups.compiler import extract_cells
from repro.skill_groups.runtime import prelude
from repro.skill_groups.versions import validate_version, validate_guard
from repro.skill_groups.routing import fit_router, choose_version, validate_policy, DIM


def rule(width):
    return {'cut_expression': '0', 'max_statements': width, 'interface_mode': 'sequence'}


def version():
    return {'id': 'counted_moves', 'parents': [], 'scope': 'psm', 'rationale': 'test group memory',
        'failure_boundary': 'test fixture only', 'applicability': "method == 'move_to'",
        'body': "values = dict(args)\ncount = memory.get('moves', 0)\nvalues['max_steps'] = args['max_steps'] + count\nmemory['moves'] = count + 1\nreturn original(values)"}


def compiled(source, width=8, versions=(), policy=None, scope='psm'):
    cells, graph = extract_cells([{'title': 'fixture', 'code': source}], rule(width), scope)
    return prelude(graph, list(versions), policy, 50)+'\n'+cells[0]['code'], graph


class Robot:
    n_arms = 1
    def __init__(self, events, fail_at=None): self.events, self.fail_at, self.moves, self.queries = events, fail_at, 0, 0
    def state(self, arm=0):
        self.queries += 1
        return SimpleNamespace(step=self.moves, steps_left=50-self.moves, holding=False,
                               world_scale=1., goal_dist=.01, tip_pos=[0., 0., 0.])
    def move_to(self, xyz, gripper, *, arm=0, target_yaw=None, target_pitch=None, tol=None, step_clip=None, max_steps=40):
        self.moves += 1
        if self.moves == self.fail_at: raise RuntimeError('native fixture failure')
        value = SimpleNamespace(reached=True, steps_used=max_steps, target_xyz=xyz)
        self.events.append(('move', xyz, gripper, arm, max_steps))
        return value


class GroupCompilerTests(unittest.TestCase):
    def execute(self, source, **scope):
        with contextlib.redirect_stdout(io.StringIO()) as stream: exec(source, scope)
        return scope, stream.getvalue()

    def test_original_argument_order_defaults_and_native_return_are_preserved(self):
        source = 'answer = robo.move_to(gripper=np.negative(1), max_steps=np.int64(7), xyz=np.array([1,2,3]))'
        outcomes = []
        for code in (source, compiled(source)[0]):
            events = []
            def mark(key, value): events.append(key); return value
            numerical = SimpleNamespace(negative=lambda x: mark('gripper', -x), int64=lambda x: mark('steps', x), array=lambda x: mark('xyz', x))
            robot = Robot(events)
            scope, _ = self.execute(code, robo=robot, np=numerical)
            outcomes.append((events, vars(scope['answer']), robot.queries))
        self.assertEqual(*outcomes)
        self.assertEqual(outcomes[0][0][:3], ['gripper', 'steps', 'xyz'])
        self.assertEqual(outcomes[0][-1], 0)

    def test_partial_source_writes_survive_native_exception(self):
        source = 'progress = 1\nfirst = robo.move_to([1,0,0], -1)\nprogress = 2\nsecond = robo.move_to([2,0,0], -1)'
        outcomes = []
        for code in (source, compiled(source)[0]):
            events = []
            scope = {'robo': Robot(events, fail_at=2), 'np': np}
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError): exec(code, scope)
            outcomes.append((scope['progress'], vars(scope['first']), 'second' in scope, events))
        self.assertEqual(*outcomes)

    def test_structure_changes_memory_lifetime_and_decision_cost(self):
        source = 'a = robo.move_to([1,0,0], -1, max_steps=5)\nb = robo.move_to([2,0,0], -1, max_steps=5)'
        outcomes = []
        for width in (1, 8):
            text, graph = compiled(source, width, [version()], {'kind': 'fixed', 'version': 'counted_moves'})
            robot = Robot([])
            scope, logs = self.execute(text, robo=robot, np=np)
            outcomes.append((scope['a'].steps_used, scope['b'].steps_used, robot.queries))
            self.assertEqual(logs.count('GROUP_RETURN '), 2)
            self.assertEqual(graph['unwrapped_native_actions'], 0)
        self.assertEqual(outcomes, [(5, 5, 2), (5, 6, 1)])

    def test_loop_and_helper_entries_do_not_share_memory_accidentally(self):
        source = 'def go(x):\n    a = robo.move_to([x,0,0], -1, max_steps=5)\n    return robo.move_to([x,1,0], -1, max_steps=5)\nanswers = [go(i).steps_used for i in range(3)]'
        text, graph = compiled(source, 8, [version()], {'kind': 'fixed', 'version': 'counted_moves'})
        robot = Robot([])
        scope, logs = self.execute(text, robo=robot, np=np)
        self.assertEqual(scope['answers'], [6, 6, 6])
        self.assertEqual(robot.queries, 3)
        self.assertEqual(logs.count('GROUP_ENTRY '), 3)
        self.assertEqual(graph['static_groups'], 1)

    def test_surface_differences_share_role_interface_and_body(self):
        sources = ['r = robo.move_to([1,2,3], -1, max_steps=5)',
                   'other = robo.move_to(max_steps=8, gripper=-1, xyz=point)']
        keys = []
        for source in sources:
            text, graph = compiled(source, 8, [version()], {'kind': 'fixed', 'version': 'counted_moves'})
            _, logs = self.execute(text, robo=Robot([]), np=np, point=[1,2,3])
            self.assertEqual(logs.count('GROUP_RETURN '), 1)
            keys.append(set(graph['interfaces']))
        self.assertEqual(*keys)

    def test_private_bindings_and_side_effecting_guards_rejected(self):
        for source in ('hs_context_0 = {}', 'def f(hs_counter):\n    return 1', 'robo = other', 'robo.move_to = helper'):
            with self.assertRaises(ValueError): compiled(source)
        for guard in ('robo.state()', "memory.pop('x')", "original(args)", "group.__class__"):
            with self.assertRaises(ValueError): validate_guard(guard)
        bad = version(); bad['body'] = 'return robo.task'
        with self.assertRaises(ValueError): validate_version(bad)


class GroupRoutingTests(unittest.TestCase):
    def samples(self):
        return [{'id': str(i), 'version': 'counted_moves', 'scope': 'psm', 'cluster': 'scene'+str(i),
                 'features': [0.]*DIM, 'value': .5, 'evidence_sha256': 'paired'} for i in range(2)]

    def test_global_version_model_transfers_without_program_or_group_key(self):
        samples = self.samples()
        model = fit_router(samples)
        p = validate_policy({'kind': 'learned', 'models': model['models'], 'threshold': 0.}, [version()])
        self.assertEqual(choose_version(p, 'psm', [0.]*DIM, 17, {'counted_moves': 'psm'}), 'counted_moves')
        self.assertEqual(choose_version(p, 'ecm', [0.]*DIM, 17, {'counted_moves': 'psm'}), 'original')
        far = [0.]*DIM; far[3] = 9.
        self.assertEqual(choose_version(p, 'psm', far, 17, {'counted_moves': 'psm'}), 'original')

    def test_repeated_same_scene_probes_do_not_create_support(self):
        samples = self.samples()
        for s in samples: s['cluster'] = 'same_scene'
        self.assertEqual(fit_router(samples)['models'], {})
        with self.assertRaises(ValueError): fit_router([samples[0], samples[0]])


if __name__ == '__main__': unittest.main()
