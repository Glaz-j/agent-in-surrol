import copy
import unittest
from repro.program_learning.artifacts import original_program
from repro.program_learning.analysis import python_cells
from repro.repair_transfer.proposal import build_memory,retrieve,view,validate_submission,tool


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parent=original_program(0,'NeedleReach')
        cls.item={'rationale':'preserve fixture','cells':[{'title':str(i),'code':c['code']} for i,c in enumerate(python_cells(cls.parent['responses']))],
            'finish':{'status':'success','summary':'fixture only'}}

    def test_native_complete_program_and_individual_rejection_are_separate(self):
        bad=copy.deepcopy(self.item);bad['cells']=[{'title':'invalid','code':'robo.reset()'}]
        value={'programs':{'a':self.item,'b':bad}}
        result=validate_submission(value,{'a':self.parent,'b':self.parent})
        self.assertEqual(result['targets']['a']['status'],'valid_candidate')
        self.assertEqual(result['targets']['b']['status'],'invalid_candidate')
        self.assertEqual(result['raw_submission'],value)
        with self.assertRaises(ValueError):validate_submission(value,{'a':self.parent})

    def test_complete_control_flow_is_allowed_beyond_operator_grammar(self):
        item=copy.deepcopy(self.item)
        item['cells']=[{'title':'loop','code':'for i in range(2):\n    s=robo.state()\n    if not s.terminated and not s.truncated:\n        print(robo.move_to(s.desired_goal, gripper=1, max_steps=20))'}]
        result=validate_submission({'programs':{'a':item}},{'a':self.parent})
        self.assertEqual(result['targets']['a']['status'],'valid_candidate')

    def test_retrieval_uses_methods_not_literal_positions_or_source_ids(self):
        entries=[{'id':'grip','methods':['set_gripper'],'text':'x'}, {'id':'move','methods':['move_to'],'text':'y'}, {'id':'camera','methods':['roll_to'],'text':'z'}]
        a=retrieve(['robo.move_to([1,2,3],-1)'],entries)
        b=retrieve(['robo.move_to(target,gripper=closed)'],entries)
        self.assertEqual(a,b);self.assertEqual([r['id'] for r in a],['move'])
        self.assertEqual(retrieve(['robo.state()'],entries),[])

    def test_direct_has_no_memory_and_views_exclude_host_metadata(self):
        cards={'NeedleReach':{'interface':'psm','instruction':'reach','success':'native goal'}}
        parents={'a':self.parent};interfaces={'psm':'public API'}
        memory={'text_guidance':[{'id':'m','methods':['move_to'],'text':'guide'}],'code_retrieval':[]}
        direct=view('direct',parents,interfaces,cards,memory);text=view('text_guidance',parents,interfaces,cards,memory)
        self.assertEqual(direct['targets']['a']['retrieved'],[])
        self.assertTrue(text['targets']['a']['retrieved'])
        for k in ('source','seed','condition','bundle_path','source_policy_sha256'):
            self.assertNotIn(k,direct['targets']['a'])
        self.assertEqual(set(tool(['a'])['function']['parameters']['properties']['programs']['properties']),{'a'})


if __name__=='__main__':unittest.main()
