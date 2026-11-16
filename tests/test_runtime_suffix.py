import ast
import copy
import json
import unittest

from repro.recovery_runtime_suffix.context import contexts, describe, UNKNOWN


def parent(code):
    return {'responses': [{'tool_calls': [{'function': {'name': 'python', 'arguments': json.dumps({'code': code})}}]}]}


class RuntimeSuffixTests(unittest.TestCase):
    def test_operation_order_shared_clock_and_terminal_guard(self):
        p = parent('s=robo.state()\np=s.tip_pos\nrobo.move_to(p,-1)\n'
            'q=p.copy()\nq[2]=4\nrobo.move_to_both(q,1,p,-1,max_steps=7)\n'
            'if not robo.done:\n robo.set_gripper(False,steps=3)\n')
        before = copy.deepcopy(p); sites = contexts(p)
        self.assertEqual(sites[0]['descriptor'], (True, ((2,-1,1,-1,7,False), (3,0,1,None,3,True))))
        self.assertEqual(p, before)

    def test_renaming_and_world_coordinates_do_not_change_context(self):
        a = 'p=[1,2,3]\nrobo.move_to(p,-1)\nq=p.copy()\nq[2]=4\nrobo.move_to(q,1,max_steps=7)'
        b = 'position=[8,9,10]\nrobo.move_to(position,-1)\ntarget=position.copy()\ntarget[2]=99\nrobo.move_to(target,1,max_steps=7)'
        # Literal program names and positions never enter the actor descriptor.
        self.assertEqual([s['descriptor'] for s in contexts(parent(a))],
            [s['descriptor'] for s in contexts(parent(b))])

    def test_unknown_branch_remains_partial(self):
        statements = ast.parse('robo.set_gripper(True)\nif flag:\n robo.move_to([0,0,0],-1)\nrobo.set_gripper(False)').body
        descriptor, barrier = describe(statements, 0)
        self.assertEqual(descriptor, (False, ((3,0,-1,None,4,False),)))
        self.assertEqual(barrier['statement'], 1)

    def test_nested_observation_at_current_move_is_not_silently_missed(self):
        with self.assertRaises(ValueError):
            contexts(parent('print(robo.move_to([0,0,0],-1),robo.state())'))

    def test_mask_is_unknown_not_empty_complete_suffix(self):
        self.assertEqual(UNKNOWN, (False, ()))
        self.assertNotEqual(UNKNOWN, describe([], 0)[0])


if __name__ == '__main__': unittest.main()
