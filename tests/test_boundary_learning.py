import ast
import copy
import unittest

from repro.boundary_learning.compiler import compile_layout,validate_rule,priority,NAMES,strip_checkpoint
from repro.boundary_learning.proposal import validate_population
from repro.monitor_evolution.checkpoints import compile_boundaries,online_cell
from repro.program_learning.artifacts import original_program
from scripts.run_monitor_factorial import NOOP


class BoundaryTests(unittest.TestCase):
    def test_only_declared_static_features_can_rank_boundaries(self):
        for code in ('task==1','robo.state()','move.__class__','[1][0]','10**10','100000'):
            with self.subTest(code=code),self.assertRaises(ValueError):validate_rule({'priority_expression':code,'max_new_boundaries':3})
        features={k:0 for k in NAMES};features['next_release']=True
        self.assertEqual(priority({'priority_expression':'100*next_release + move','max_new_boundaries':3},features),100.)

    def test_splitting_preserves_statements_and_reserves_runtime_model_slot(self):
        for task,source in (('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2)):
            with self.subTest(task=task):
                parent=original_program(source,task);ref={'test':'boundary'}
                base=compile_boundaries(parent,NOOP,ref)
                split=compile_layout(parent,NOOP,{'priority_expression':'100*next_release + move + grip + observe','max_new_boundaries':12},ref)
                self.assertLessEqual(len(split['program']['candidate']['cells']),15)
                self.assertGreater(split['layout']['compiled_cells'],split['layout']['original_cells'])
                def statements(app):return [ast.dump(n,include_attributes=False) for cell in app['program']['candidate']['cells'][1:] for n in strip_checkpoint(cell)]
                self.assertEqual(statements(base),statements(split))
                online_cell(split['program'],'print(robo.state())')
                if task=='BiPegTransfer':self.assertTrue(any(s['features']['next_release'] for s in split['layout']['selected']))

    def test_zero_cut_matches_existing_runtime_candidate_exactly(self):
        parent=original_program(1,'NeedlePick');ref={'test':'no-cut'}
        a=compile_boundaries(parent,NOOP,ref)['program']['candidate']
        b=compile_layout(parent,NOOP,{'priority_expression':'0','max_new_boundaries':0},ref)['program']['candidate']
        self.assertEqual([ast.dump(ast.parse(c['code']),include_attributes=False) for c in a['cells']],
            [ast.dump(ast.parse(c['code']),include_attributes=False) for c in b['cells']])

    def test_identical_control_different_placement_is_a_valid_population(self):
        a={**copy.deepcopy(NOOP),'id':'early','boundary_rule':{'priority_expression':'move','max_new_boundaries':2}}
        b={**copy.deepcopy(NOOP),'id':'late','boundary_rule':{'priority_expression':'next_release','max_new_boundaries':2}}
        validate_population({'pairs':[a,b]})
        b['boundary_rule']=a['boundary_rule']
        with self.assertRaisesRegex(ValueError,'identical functional'):validate_population({'pairs':[a,b]})


if __name__=='__main__':unittest.main()
