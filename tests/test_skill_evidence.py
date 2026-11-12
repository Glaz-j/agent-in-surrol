import ast
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import original_program,write_new
from repro.skill_learning.compiler import extract_cells
from repro.skill_learning.learning import structural_profile,partition_change,intervention_sample,continual_summary
from repro.skill_learning.proposal import template_library,validate_structures,validate_versions

SPLIT={'cut_expression':'1','max_statements':1,'parameterize_literals':True}
MERGE={'cut_expression':'0','max_statements':8,'parameterize_literals':True}


class SkillEvidenceTests(unittest.TestCase):
    def test_actual_split_merge_and_cross_program_reuse(self):
        cells=[{'title':'x','code':'a=robo.move_to(target, max_steps=3)\nb=robo.set_gripper(close=True)'}]
        _,split=extract_cells(cells,SPLIT);_,merged=extract_cells(cells,MERGE)
        self.assertEqual(partition_change(merged,split)['split_original_groups'],1)
        self.assertEqual(partition_change(split,merged)['merged_new_groups'],1)
        profile=structural_profile([{'program':0,'graph':split},{'program':1,'graph':split}])
        self.assertEqual(profile['cross_program_skills'],2);self.assertEqual(profile['reused_static_invocations'],2)

    def test_native_body_submission_and_rejected_unchanged_or_wrong_interface(self):
        parents=[original_program(1,'NeedlePick')];templates,_=template_library(parents,MERGE)
        key=next(iter(templates));spec=templates[key];fn=ast.parse(spec['function']).body[0]
        body='\n'.join(ast.unparse(n) for n in fn.body)
        def version(name,prefix):
            return {'kind':'skill_body','id':name,'parents':[],'rationale':'test input/output preservation','failure_boundary':'fixture only',
                'patches':[{'skill':key,'arguments':spec['arguments'],'output_count':spec['output_count'],'body':prefix+body}]}
        values={'versions':[version('one','robo.state()\n'),version('two','robo.state()\nrobo.state()\n')]}
        self.assertEqual(validate_versions(values,templates,parents,MERGE),values)
        for modify in ('unchanged','duplicate','wrong_arity','unknown_parent'):
            bad=copy.deepcopy(values)
            if modify=='unchanged':bad['versions'][0]['patches'][0]['body']=body
            if modify=='duplicate':bad['versions'][1]['patches']=copy.deepcopy(bad['versions'][0]['patches'])
            if modify=='wrong_arity':bad['versions'][0]['patches'][0]['output_count']+=1
            if modify=='unknown_parent':bad['versions'][0]['parents']=['unseen']
            with self.subTest(modify=modify),self.assertRaises(ValueError):validate_versions(bad,templates,parents,MERGE)

    def test_structure_contract_excludes_task_rules_and_duplicate_candidates(self):
        parents=[original_program(1,'NeedlePick')]
        values={'structures':[{'id':'split','structure':SPLIT,'rationale':'locality','expected_tradeoff':'more calls'},
            {'id':'merge','structure':MERGE,'rationale':'reuse','expected_tradeoff':'coarser revision'}]}
        self.assertEqual(validate_structures(values,parents),values)
        for expression in ('robo.task == "NeedlePick"','1/2','min(length,2)'):
            bad=copy.deepcopy(values);bad['structures'][0]['structure']['cut_expression']=expression
            with self.subTest(expression=expression),self.assertRaises(ValueError):validate_structures(bad,parents)

    def test_counterfactual_rejects_changed_prefix_and_wrong_version(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);a=root/'control';b=root/'probe'
            write_new(a/'actions.json',[{'step':0,'applied':[1]}]);write_new(b/'actions.json',[{'step':0,'applied':[1]}])
            event={'index':0,'skill':'a'*64,'features':[0.]*10,'version':0,'step':1,'arm':0}
            control={'valid':True,'result':{'success':False,'env_steps':2,'public_state_queries':1},'result_path':'control/result.json','receipt':{'id':'control'}}
            probe={'valid':True,'result':{'success':True,'env_steps':3,'public_state_queries':2},'result_path':'probe/result.json','receipt':{'id':'probe'}}
            def calls(path):return [event] if path==a else [{**event,'version':1}]
            with patch('repro.skill_learning.learning.pair_check'),patch('repro.skill_learning.learning.entries',side_effect=calls):
                sample,reason=intervention_sample(root,control,probe,event,1,'pair','scene')
                self.assertIsNone(reason);self.assertAlmostEqual(sample['value'],.985)
                with self.assertRaises(ValueError):intervention_sample(root,control,probe,event,2,'pair','scene')
                with patch('repro.skill_learning.learning.read',side_effect=lambda p:[{'step':0,'applied':[1 if p.parent==a else 2]}]):
                    with self.assertRaises(ValueError):intervention_sample(root,control,probe,event,1,'pair','scene')

    def test_old_task_evaluation_keeps_failures_and_identical_scene_banks(self):
        def row(success,valid=True):return {'valid':valid,'result':{'success':success}}
        before={'a':{'s0':row(True),'s1':row(False)}}
        after={'a':{'s0':row(False,False),'s1':row(True)},'b':{'s2':row(True)}}
        rows=continual_summary([before,after]);self.assertEqual(rows[1]['regressions_since_first'],1);self.assertEqual(rows[1]['repairs_since_first'],1)
        with self.assertRaises(ValueError):continual_summary([before,{'a':{'other_scene':row(True)}}])


if __name__=='__main__':unittest.main()
