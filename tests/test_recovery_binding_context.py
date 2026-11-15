import ast
import copy
import json
import unittest
import numpy as np

from repro.program_learning.artifacts import ROOT,read
from repro.program_learning.analysis import Alpha,python_cells
from repro.recovery_joint_state.compiler import sites
from repro.recovery_joint_state.compact import logged
from repro.recovery_binding_learning.context import extract,features
from repro.recovery_binding_learning.proposal import evaluate,validate_body
from repro.recovery_binding_learning.compiler import COMMIT,FIXED,application


class BindingContextTests(unittest.TestCase):
    def test_actual_descriptors_survive_source_variable_renaming(self):
        root=ROOT/'runs/recovery-joint-state-diagnostic-v2-20261116'
        for pid in range(3):
            parent=read(root/'parents'/f'{pid}.json');renamed=copy.deepcopy(parent)
            assigned=[]
            for c in python_cells(parent['responses']):
                for n in ast.walk(ast.parse(c['code'])):
                    if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id not in assigned:assigned.append(n.id)
            mapping={name:'source_alias_'+str(i) for i,name in enumerate(assigned)}
            for c in python_cells(renamed['responses']):
                call=renamed['responses'][c['response_index']]['tool_calls'][c['tool_index']]
                call['function']['arguments']=json.dumps({'code':ast.unparse(Alpha(mapping).visit(ast.parse(c['code'])))})
            left,right=sites(parent),sites(renamed)
            self.assertEqual(len(left),len(right))
            for a,b in zip(left,right):
                x,y=extract(parent,a),extract(renamed,b)
                self.assertEqual(x['descriptors'],y['descriptors'])
                self.assertEqual([mapping[n] for n in x['private_roots']],y['private_roots'])

    def test_real_snapshot_has_changes_but_no_absolute_coordinates_or_source_names(self):
        root=ROOT/'runs/recovery-joint-state-diagnostic-v2-20261116'
        parent=read(root/'parents/2.json')
        event=logged(root/'references/p2-s1802-shift','JOINT_STATE_SITE')[2]
        site=next(s for s in sites(parent) if s['statement']==event['statement'])
        spec=extract(parent,site)
        scale=read(root/'references/p2-s1802-shift/public_trace.json')[0]['returned']['state']['world_scale']
        value=features(spec,event['before'],event['fresh'],step=event['step'],horizon=50,scale=scale)
        self.assertEqual(set(value),{'bindings','context'})
        self.assertEqual(len(value['bindings']),len(spec['private_roots']))
        self.assertTrue(any(b['scaled_delta_norm']>0 for b in value['bindings']))
        for row in value['bindings']:
            self.assertFalse({'before','fresh','private_roots','statement','seed','task','name'}&set(row))

    def test_executable_operations_and_invalid_policy_access(self):
        value={'bindings':[{'kind':'vector3','scaled_delta_norm':.004}],
               'context':{'updates_left':1,'remaining_fraction':.5}}
        body="ops=[]\nfor b in bindings:\n    ops.append('refresh_xy' if context['updates_left'] > 0 and context['remaining_fraction'] > 0 and b['kind']=='vector3' else 'keep')\nreturn ops"
        self.assertEqual(evaluate(body,value),['refresh_xy'])
        value['context']['updates_left']=0
        self.assertEqual(evaluate(body,value),['keep'])
        for invalid in ("return [robo.state()]", "return [context['seed']]", "while True:\n    pass\nreturn []",
                        "ops=[]\nfor op in ops:\n    ops.append('keep')\nreturn ops", "return [bindings[0].__class__]"):
            with self.assertRaises(ValueError):validate_body(invalid)
        with self.assertRaises(ValueError):evaluate("return ['refresh_xy']",value)

    def test_coordinate_edits_preserve_unselected_values_and_container_ownership(self):
        scope={'np':np};exec(COMMIT,scope)
        for make in (list,tuple,np.array):
            old=make([1.,2.,3.]);fresh=make([4.,5.,6.])
            xy=scope['pl_binding_commit'](old,fresh,'refresh_xy')
            z=scope['pl_binding_commit'](old,fresh,'refresh_z')
            self.assertEqual(list(xy),[4.,5.,3.]);self.assertEqual(list(z),[1.,2.,6.])
            self.assertEqual(list(old),[1.,2.,3.]);self.assertEqual(list(fresh),[4.,5.,6.])
            self.assertEqual(type(xy),type(old));self.assertEqual(type(z),type(old))

    def test_three_real_sources_keep_their_native_motion_and_recovery_functions(self):
        root=ROOT/'runs/recovery-online-binding-v1-20261116'
        for pid in range(3):
            parent=read(root/'parents'/f'{pid}.json');base=read(root/'base.json')
            app=application(parent,base,{'path':'docs/recovery-binding-policy-interface-v1.md','sha256':'a'*64},FIXED['partial'])
            old=read(root/'prepared/partial'/f'{pid}.json')
            def transport(app):
                nodes=ast.parse(app['program']['candidate']['cells'][0]['code']).body
                return {n.name:ast.dump(n,include_attributes=False) for n in nodes
                        if isinstance(n,ast.FunctionDef) and n.name in ('pl_observe','pl_move','pl_both','pl_grip','pl_monitor','pl_repair')}
            self.assertEqual(transport(old),transport(app))
            self.assertEqual(app['binding_policy']['source_statements_sha256'],old['online_binding']['source_statements_sha256'])
            self.assertEqual(app['program']['max_episode_steps'],parent['max_episode_steps'])


if __name__=='__main__':unittest.main()
