import json
from pathlib import Path
import unittest
from unittest.mock import patch

from repro.recovery_joint_state import study
from repro.recovery_joint_state.compiler import sites


def parent(observation='s', position='g', anchor='high'):
    code = (f'{observation}=robo.state()\n{position}=np.array({observation}.grasp_point)\n'
            f'{anchor}={position}[2]+.15\nrobo.move_to([{position}[0],{position}[1],{anchor}],1)')
    return {'max_episode_steps':50, 'responses':[{'tool_calls':[{'function':{
        'name':'python','arguments':json.dumps({'code':code})}}]}]}


class JointStudyTests(unittest.TestCase):
    def test_fixed_mask_tracks_observation_provenance_under_renaming(self):
        for obs,pos,anchor in (('s','g','high'), ('reading','point','reference_height')):
            p=parent(obs,pos,anchor)
            self.assertEqual(study.direct_positions(p,sites(p)[0]),[pos])

    def test_site_choice_has_no_result_dependency_and_retains_unavailable_reason(self):
        p=parent()
        site=sites(p)[0]
        event={'statement':site['statement'],'checkpoint':0,'step':10,'repair_invocations_before':0,
               'before':{'g':[0.,0.,0.]},'fresh':{'g':[.02,0.,0.]}}
        public=[{'name':'view_env_state','returned':{'state':{'world_scale':5.,'success':False}},'before':[{'step':0}]},
                {'name':'move_to','before':[{'step':10}]}]
        with patch.object(study,'logged',return_value=[event]), patch.object(study,'trace',return_value=public), patch.object(study,'read',side_effect=AssertionError('no result reads')):
            first=study.choose(Path('unused'),p,.001)
            self.assertEqual(first['selected']['partial_roots'],['g'])
            public[0]['returned']['state']['success']=True
            self.assertEqual(study.choose(Path('unused'),p,.001),first)
            event['fresh']['g']=[.001,0.,0.]
            below=study.choose(Path('unused'),p,.001)
            self.assertIsNone(below['selected'])
            self.assertEqual(below['candidates'][0]['unavailable_reason'],'below_frozen_discrepancy_threshold')
            event['fresh']['g']=[.02,0.,0.]
            event['repair_invocations_before']=2
            exhausted=study.choose(Path('unused'),p,.001)
            self.assertIsNone(exhausted['selected'])
            self.assertEqual(exhausted['candidates'][0]['unavailable_reason'],'no_remaining_intervention_budget')

    def test_precommit_comparison_includes_full_host_state_but_excludes_treatment_target(self):
        site={'statement':4,'checkpoint':1,'step':3,'before':{'g':[1,2,3]},'fresh':{'g':[2,2,3]}}
        selected={'site':site,'public_call_index':1}
        public=[{'name':'view_env_state','before':[{'step':3,'holding':False}]},
                {'name':'move_to','before':[{'step':3,'holding':False}], 'arguments':{'xyz':[1,2,3]}}]
        def logs(_,prefix): return [site] if prefix=='JOINT_STATE_SITE' else []
        with patch.object(study,'logged',side_effect=logs),patch.object(study,'trace',return_value=public),patch.object(study,'read',return_value=[0,1,2,3]):
            a=study.precommit(Path('unused'),selected)
            # Snapshot the Python object as well as the values, as actual JSON
            # readers return independent objects for the two native executions.
            a=json.loads(json.dumps(a))
            public[1]['arguments']['xyz']=[2,2,3]
            self.assertEqual(study.precommit(Path('unused'),selected),a)
            public[1]['before'][0]['holding']=True
            self.assertNotEqual(study.precommit(Path('unused'),selected),a)


if __name__=='__main__':unittest.main()
