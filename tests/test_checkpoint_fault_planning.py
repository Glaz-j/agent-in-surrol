import unittest

from repro.recovery_checkpoint_fault.planning import checkpoints, unique_schedules


def call(start, stop, name='move_to'):
    return {'name':name, 'before':[{'step':start}], 'after':[{'step':stop}]}


class CheckpointPlanningTests(unittest.TestCase):
    def evidence(self):
        events = [{'index':i, 'step':step, 'repair_steps':0, 'allowed':live}
            for i, (step, live) in enumerate(((2, True), (2, True), (5, False)))]
        actions = [{'step':i, 'requested':[0,0,0,0,-1]} for i in range(5)]
        trace = [call(0,2), call(2,2), call(2,5, 'set_gripper')]
        sites = [{'statement':i+10} for i in range(4)]
        return events, actions, trace, sites

    def test_checkpoint_uses_next_physical_action_and_retains_missing_sites(self):
        rows = checkpoints(*self.evidence())
        self.assertEqual([r['supported'] for r in rows], [True, True, False, False])
        self.assertEqual(rows[0]['first_primitive'], 'set_gripper')
        self.assertEqual(rows[0]['first_trace_index'], 2)
        self.assertEqual(rows[3]['reason'], 'source_checkpoint_not_visited')

    def test_aliases_do_not_become_independent_attempts(self):
        rows = checkpoints(*self.evidence())
        augmented = [{**r, 'id':str(i), 'controller':'a', 'program':0, 'seed':1, 'fault_arm':0}
            for i, r in enumerate(rows)]
        result = unique_schedules(augmented)
        self.assertFalse(result[0]['schedule_alias'])
        self.assertTrue(result[1]['schedule_alias'])
        self.assertEqual(result[1]['schedule_representative'], '0')
        other = {**augmented[1], 'id':'b', 'controller':'b'}
        self.assertFalse(unique_schedules([augmented[0], other])[1]['schedule_alias'])

    def test_rejects_invented_mid_primitive_checkpoint_and_clock_gaps(self):
        events, actions, trace, sites = self.evidence()
        events[0]['step'] = 1
        with self.assertRaises(ValueError): checkpoints(events, actions, trace, sites)
        events, actions, trace, sites = self.evidence()
        trace[2]['before'][0]['step'] = 3
        with self.assertRaises(ValueError): checkpoints(events, actions, trace, sites)

    def test_native_horizon_and_termination_remain_explicit(self):
        events, actions, trace, sites = self.evidence()
        rows = checkpoints(events, actions, trace, sites, horizon=5, duration=4)
        self.assertEqual(rows[0]['reason'], 'full_declared_window_outside_native_horizon')
        events[-1]['allowed'] = True
        rows = checkpoints(events, actions, trace, sites)
        self.assertEqual(rows[2]['reason'], 'no_subsequent_clean_physical_action')


if __name__ == '__main__': unittest.main()
