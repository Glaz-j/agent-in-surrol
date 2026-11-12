import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new, read
from repro.program_learning.proposals import request_bytes
from repro.skill_factorial_reachable import search
from scripts import run_skill_group_factorial_v5 as runner
from scripts.audit_skill_group_v5_snapshot import expected_contract
from scripts.report_skill_group_factorial_v5 import Audit


class FactorialContractTests(unittest.TestCase):
    def test_all_four_search_branches_generate_matching_namespaced_requests(self):
        for branch in ('A','joint','atomic','fixed'):
            structure=search.ATOMIC if branch=='atomic' else runner.BASE_STRUCTURE if branch=='fixed' else None
            for round_index in range(2):
                with self.subTest(branch=branch,round=round_index), TemporaryDirectory() as directory:
                    out=Path(directory)
                    view={'branch':branch,'round':round_index,'required_structure':structure}
                    with patch.object(search,'feedback_view',return_value=view), patch.object(search,'propose',return_value={'status':'provider_error'}) as call:
                        result=search.generate(out,{'proposal_timeout_s':10},[],{},{},branch=branch,round_index=round_index,
                                               fixed_structure=structure,ledger=None,api_key='fixture')
                    self.assertEqual(result,([],None))
                    raw,tool,_,_,validator=call.call_args.args
                    ns,required,system,expected_tool=expected_contract(f'search/{branch}/round{round_index}/proposal',view,{'rounds':2})
                    self.assertEqual(ns,branch.lower()+f'_r{round_index}_')
                    self.assertEqual(tool,expected_tool)
                    self.assertEqual(raw,request_bytes([{'role':'system','content':system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],tool))
                    self.assertEqual(read(out/f'search/{branch}/round{round_index}/request.planned.json'),json.loads(raw))
                    with self.assertRaisesRegex(ValueError,'outside this request namespace'):
                        validator({'candidates':[{'id':'wrong_namespace','structure':required}]})
                    properties=tool['function']['parameters']['properties']['candidates']['items']['properties']
                    self.assertIn(ns,properties['id']['pattern'])
                    if structure:
                        self.assertEqual(properties['structure']['properties']['max_statements']['enum'],[structure['max_statements']])

    def test_other_round_branch_alias_or_control_structure_is_rejected(self):
        view={'branch':'A','round':0,'required_structure':None}
        for path in ('search/A/round00/proposal','search/A/round2/proposal','search/B/round0/proposal','search/joint/round0/proposal'):
            with self.subTest(path=path),self.assertRaises(ValueError): expected_contract(path,view,{'rounds':2})
        with self.assertRaisesRegex(ValueError,'structure differs'):
            expected_contract('search/fixed/round0/proposal',{'branch':'fixed','round':0,'required_structure':None},{'rounds':2})
        with self.assertRaises(ValueError): search.request_contract('A',True,None)

    def test_full_learning_auditor_reconstructs_A_request_without_uppercase_id(self):
        with TemporaryDirectory() as directory:
            out=Path(directory); view={'branch':'A','round':0,'required_structure':None}
            ns,system,tool=search.request_contract('A',0,None)
            raw=request_bytes([{'role':'system','content':system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],tool)
            base=out/'search/A/round0'; write_new(base/'view.json',view)
            (base/'request.planned.json').write_bytes(raw)
            write_new(base/'proposal/claim.json',{'sha256':'paid'})
            (base/'proposal/request.body.json').write_bytes(raw)
            write_new(base/'proposal/result.json',{'status':'provider_error'})
            a=Audit.__new__(Audit); a.out=out; a.splits={'development':[]}
            a.auxiliary=set(); a.models=set(); a.accounted=set()
            with patch('scripts.report_skill_group_factorial_v5.feedback_view',return_value=view):
                self.assertEqual(a.generate({}, {}, 'A',0,None),([],None))
            self.assertEqual(a.accounted,{'paid'})
            self.assertEqual(a.models,{'search/A/round0/proposal'})

    def test_missing_complete_compiler_evidence_prevents_preparation(self):
        with TemporaryDirectory() as directory:
            out=Path(directory)/'unprepared'
            with patch.object(runner,'validated_compiler_evidence',side_effect=ValueError('compiler prerequisite missing')):
                with self.assertRaisesRegex(ValueError,'prerequisite'): runner.prepare(out)
            self.assertFalse(out.exists())


if __name__=='__main__': unittest.main()
