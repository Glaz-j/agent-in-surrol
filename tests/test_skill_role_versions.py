import ast
import contextlib
import copy
import io
from types import SimpleNamespace
import unittest
import numpy as np

from repro.skill_roles.compiler import extract_cells
from repro.skill_learning.compiler import library
from repro.skill_policy.proposal import validate_versions
from tests.test_skill_roles import Robot


def version(spec,name,extra):
    bindings={r:a for r,a in zip(spec['argument_roles'],spec['arguments'])}
    arguments=[r+'='+a for r,a in bindings.items() if r!='max_steps']
    arguments.append('max_steps=('+bindings['max_steps']+'+'+str(extra)+' if '+bindings['gripper']+' < 0 else '+bindings['max_steps']+')')
    return {'kind':'skill_body','id':name,'parents':[],'rationale':'test conditional role transfer','failure_boundary':'only closed-gripper invocation',
        'patches':[{'skill':spec['key'],'arguments':spec['arguments'],'output_count':1,
            'body':'result = robo.move_to('+', '.join(arguments)+')\nreturn (result,)'}]}


class ObservedRobot(Robot):
    n_arms=1
    def state(self,arm=0):
        return SimpleNamespace(step=0,world_scale=1.,steps_left=50,goal_dist=0.,tip_pos=[0.,0.,0.],grasp_point=None,holding=False)


class RoleVersionTests(unittest.TestCase):
    def test_same_conditional_body_executes_across_expression_and_keyword_shapes(self):
        _,training=extract_cells([{'title':'train','code':'robo.move_to(target,-1,max_steps=3)'}],'psm')
        spec=next(iter(training['templates'].values()));versions=[version(spec,'extra_two',2),version(spec,'extra_four',4)]
        validate_versions({'versions':versions},training['templates'],[])
        examples=[('answer=robo.move_to([s.x,2,3], -1, max_steps=3)',5),
                  ('answer=robo.move_to(gripper=-1, xyz=target, max_steps=7)',9),
                  ('answer=robo.move_to(target, 1, max_steps=7)',7)]
        for source,expected in examples:
            cells,graph=extract_cells([{'title':'transfer','code':source}],'psm')
            prelude,apps=library(graph,versions,{'kind':'fixed','version':1})
            self.assertTrue(apps[spec['key']][1]['edits'])
            events=[];scope={'robo':ObservedRobot(events),'np':np,'s':SimpleNamespace(x=1),'target':[1,2,3]}
            with contextlib.redirect_stdout(io.StringIO()):exec(prelude+'\n'+cells[0]['code'],scope)
            self.assertEqual(scope['answer'][-1],expected)
            self.assertEqual(len(events),1)

    def test_identity_duplicate_and_return_contract_rejections(self):
        _,graph=extract_cells([{'title':'fixture','code':'robo.move_to(target,-1)'}],'psm')
        spec=next(iter(graph['templates'].values()));a=version(spec,'a',2);b=version(spec,'b',4)
        duplicate=copy.deepcopy(a);duplicate['id']='b'
        with self.assertRaises(ValueError):validate_versions({'versions':[a,duplicate]},graph['templates'],[])
        broken=copy.deepcopy(b);broken['patches'][0]['body']='return ()'
        with self.assertRaises(ValueError):validate_versions({'versions':[a,broken]},graph['templates'],[])
        identity=copy.deepcopy(b);fn=ast.parse(spec['function']).body[0]
        identity['patches'][0]['body']=ast.unparse(ast.Module(body=fn.body,type_ignores=[]))
        with self.assertRaises(ValueError):validate_versions({'versions':[a,identity]},graph['templates'],[])


if __name__=='__main__':unittest.main()
