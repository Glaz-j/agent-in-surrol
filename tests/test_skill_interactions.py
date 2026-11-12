import ast
import contextlib
import io
import unittest
import numpy as np

from test_skill_learning import Robot,MERGE
from repro.skill_learning.compiler import extract_cells,library
from repro.skill_continual.interactions import validate_schedule,instrument,compile_schedule
from repro.program_learning.artifacts import original_program


class JointSkillTests(unittest.TestCase):
    def fixture(self):
        changed,graph=extract_cells([{'title':'fixture','code':'a=robo.move_to(target,max_steps=3)\nb=robo.move_to(goal,max_steps=7)'}],MERGE)
        # A width-one partition creates a reused canonical actuation interface.
        rule={**MERGE,'max_statements':1}
        changed,graph=extract_cells([{'title':'fixture','code':'a=robo.move_to(target,max_steps=3)\nb=robo.move_to(goal,max_steps=7)'}],rule)
        key=next(iter(graph['templates']));spec=graph['templates'][key]
        versions=[{'kind':'skill_body','id':name,'parents':[],'rationale':'fixture','failure_boundary':'fixture',
            'patches':[{'skill':key,'arguments':spec['arguments'],'output_count':1,
                'body':f'result = robo.move_to(arg0,max_steps=arg1+{delta})\nreturn (result,)'}]} for name,delta in (('one',1),('two',2))]
        prelude,apps=library(graph,versions,{'kind':'fixed','version':0})
        return key,prelude+'\n'+changed[0]['code'],apps

    def test_joint_assignment_changes_two_actual_calls_and_logs_both(self):
        key,code,apps=self.fixture();schedule=[{'index':0,'skill':key,'version':1},{'index':1,'skill':key,'version':2}]
        validate_schedule(schedule,apps);robot=Robot();scope={'robo':robot,'np':np,'target':[1,2,3],'goal':[4,5,6]}
        with contextlib.redirect_stdout(io.StringIO()) as stream:exec(instrument(code,schedule),scope)
        self.assertEqual([call[2] for call in robot.calls],[4,9]);self.assertEqual(robot.queries,2)
        self.assertIn('"version": 1',stream.getvalue());self.assertIn('"version": 2',stream.getvalue())

    def test_wrong_skill_at_index_cannot_receive_another_skills_patch(self):
        key,code,apps=self.fixture();robot=Robot();scope={'robo':robot,'np':np,'target':[1,2,3],'goal':[4,5,6]}
        with contextlib.redirect_stdout(io.StringIO()):exec(instrument(code,[{'index':0,'skill':'f'*64,'version':1}]),scope)
        self.assertEqual([call[2] for call in robot.calls],[3,7])
        with self.assertRaises(ValueError):validate_schedule([{'index':0,'skill':'f'*64,'version':1}],apps)
        with self.assertRaises(ValueError):validate_schedule([{'index':0,'skill':key,'version':1}]*2,apps)

    def test_schedule_passes_the_full_native_candidate_contract(self):
        from repro.skill_learning.proposal import template_library
        parent=original_program(1,'NeedlePick');templates,_=template_library([parent],MERGE);key=next(iter(templates));spec=templates[key]
        fn=ast.parse(spec['function']).body[0];body='robo.state()\n'+'\n'.join(ast.unparse(n) for n in fn.body)
        version={'kind':'skill_body','id':'observe','parents':[],'rationale':'fixture','failure_boundary':'fixture',
            'patches':[{'skill':key,'arguments':spec['arguments'],'output_count':spec['output_count'],'body':body}]}
        app=compile_schedule(parent,MERGE,[version],{'kind':'test'},[{'index':0,'skill':key,'version':1}])
        self.assertEqual(app['program']['task'],parent['task']);self.assertEqual(app['joint_schedule'][0]['version'],1)


if __name__=='__main__':unittest.main()
