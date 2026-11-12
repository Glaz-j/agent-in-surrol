import ast
import copy
import unittest

from repro.operator_learning.edits import validate_operator,rewrite_cells,apply_operator
from repro.operator_learning.proposal import validate_population
from repro.program_learning.artifacts import original_program


def operator():
    return {'id':'budget','origin':'induction','parents':[],'rationale':'Synthetic test','failure_boundary':'Synthetic test',
        'rules':[{'before':'robo.move_to(CAP_target, gripper=-1, max_steps=CAP_cap)',
            'after':'robo.move_to(CAP_target, gripper=-1, max_steps=min(40, robo.state().steps_left))',
            'selection':'last','capture_types':{'CAP_target':'expression','CAP_cap':'number'}}]}


class EditTests(unittest.TestCase):
    def test_keyword_order_extra_arguments_and_nonmatching_code_preserved(self):
        op=operator();validate_operator(op)
        code='x=robo.state()\nrobo.move_to(a, max_steps=3, arm=1, gripper=-1, step_clip=v)\nrobo.move_to(b, gripper=-1, max_steps=5, target_yaw=y)\nrobo.set_gripper(False, steps=4)'
        cells,edits=rewrite_cells([{'title':'a','code':code}],op)
        self.assertEqual(len(edits),1)
        tree=ast.parse(cells[0]['code']);original=ast.parse(code)
        self.assertEqual(ast.dump(tree.body[0]),ast.dump(original.body[0]))
        self.assertEqual(ast.dump(tree.body[1]),ast.dump(original.body[1]))
        self.assertEqual(ast.dump(tree.body[3]),ast.dump(original.body[3]))
        self.assertEqual([k.arg for k in tree.body[2].value.keywords],['gripper','max_steps','target_yaw'])
        self.assertIn('target_yaw=y',cells[0]['code'])

    def test_multiple_cells_lexical_last_not_one_per_cell(self):
        op=operator()
        cells,edits=rewrite_cells([{'title':'a','code':'robo.move_to(a, gripper=-1, max_steps=3)'},
            {'title':'b','code':'robo.move_to(b, gripper=-1, max_steps=4)'}],op)
        self.assertEqual([e['cell'] for e in edits],[1])
        self.assertNotIn('steps_left',cells[0]['code'])

    def test_numeric_predicate_rejects_variable_and_boolean_cap(self):
        for cap in ('limit','True'):
            _,edits=rewrite_cells([{'title':'a','code':f'robo.move_to(a, gripper=-1, max_steps={cap})'}],operator())
            self.assertEqual(edits,[])

    def test_repeated_capture_must_match(self):
        op=operator();op['rules'][0].update(before='robo.move_to(CAP_x, step_clip=CAP_x)',
            after='robo.move_to(CAP_x, step_clip=CAP_x, max_steps=4)',capture_types={'CAP_x':'expression'})
        validate_operator(op)
        _,edits=rewrite_cells([{'title':'a','code':'robo.move_to(a, step_clip=b)'}],op)
        self.assertEqual(edits,[])

    def test_reject_unbound_names_task_identity_and_dropped_keyword(self):
        for after in ('robo.move_to(CAP_missing, gripper=-1, max_steps=4)',
                      'robo.move_to(target, gripper=-1, max_steps=4)',
                      'robo.move_to(CAP_target, gripper=-1, max_steps=4 if robo.task else 5)',
                      'robo.move_to(CAP_target, gripper=-1)'):
            op=operator();op['rules'][0]['after']=after
            with self.assertRaises(ValueError):validate_operator(op)

    def test_native_candidate_and_original_lineage(self):
        parent=original_program(1,'NeedlePick');r=apply_operator(parent,operator(),{'test':'synthetic'})
        self.assertEqual(r['status'],'applied')
        self.assertEqual(r['program']['parent_program_sha256'],parent['sha256'])
        self.assertEqual(r['program']['max_episode_steps'],parent['max_episode_steps'])
        self.assertEqual(len(r['edits']),1)

    def test_population_requires_real_parent_references_and_distinct_rules(self):
        ops=[]
        for i in range(3):
            op=operator();op['id']=f'op{i}';op['rules'][0]['after']=op['rules'][0]['after'].replace('40',str(30+i));ops.append(op)
        self.assertEqual(len(validate_population({'operators':ops})['operators']),3)
        altered=copy.deepcopy(ops);altered[1]['rules']=copy.deepcopy(altered[0]['rules'])
        with self.assertRaises(ValueError):validate_population({'operators':altered})
        altered[0]['origin']='mutation';altered[0]['parents']=['not_a_parent']
        with self.assertRaises(ValueError):validate_population({'operators':altered},parents=['op0'],round_index=1)


if __name__=='__main__':unittest.main()
