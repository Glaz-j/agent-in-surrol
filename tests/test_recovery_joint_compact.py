import ast
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT,read
from repro.recovery_joint_state import compact
from repro.recovery_joint_state.compiler import application,sites


def messages(lines):
    return [{'role':'tool','content':json.dumps({'stdout':'\n'.join(lines)})}]


class CompactJointTests(unittest.TestCase):
    def test_join_retains_exact_numeric_values_and_rejects_omissions_or_unpaired_records(self):
        meta={'statement':5,'checkpoint':1,'step':12,'repair_invocations_before':0}
        snap={'statement':5,'selected_roots':['g'],'before':{'g':[1/7,2.,3.]},
              'fresh':{'g':[2/7,2.,3.]},'after':{'g':[2/7,2.,3.]}}
        a='JOINT_STATE_SITE '+json.dumps(meta);b='MEMORY_PATCH_EVENT '+json.dumps(snap)
        with patch.object(compact,'read',return_value=messages([a,b])):
            self.assertEqual(compact.logged(Path('unused'),'JOINT_STATE_SITE'),[{**meta,'before':snap['before'],'fresh':snap['fresh']}])
        for lines in ([a],[b],[a,a,b],[a,b,a,b],[a,'... [100 chars omitted] ...',b]):
            with patch.object(compact,'read',return_value=messages(lines)),self.assertRaises(ValueError):
                compact.logged(Path('unused'),'JOINT_STATE_SITE')

    def test_actual_stopped_reference_is_rejected_instead_of_salvaging_its_suffix(self):
        directory=ROOT/'runs/recovery-joint-state-diagnostic-v1-20261116/references/p2-s1802-clean'
        with self.assertRaisesRegex(ValueError,'omitted'):
            compact.logged(directory,'JOINT_STATE_SITE')

    def test_three_real_compilations_change_only_duplicate_log_fields(self):
        root=ROOT/'runs/recovery-memory-preflight-v1-20261116'
        base=read(root/'base.json');ref={'path':'docs/recovery-joint-state-diagnostic-v2.md','sha256':'a'*64}
        def strip(cells):
            result=[]
            for cell in cells:
                tree=ast.parse(cell['code'])
                tree.body=[n for n in tree.body if not ast.unparse(n).startswith("print('JOINT_STATE_SITE '")]
                result.append(ast.dump(tree,include_attributes=False))
            return result
        for pid in range(3):
            parent=read(root/'parents'/f'{pid}.json');site=sites(parent)[0]
            kwargs={'statement':site['statement'],'selected_roots':site['refreshed_bindings'],'body':base['pair']['repair_body']}
            old=application(parent,base,ref,**kwargs);new=compact.application(parent,base,ref,**kwargs)
            self.assertEqual(strip(old['program']['candidate']['cells']),strip(new['program']['candidate']['cells']))
            self.assertEqual(old['memory_interventions'],new['memory_interventions'])
            self.assertEqual(old['joint_state_probe']['transport_sha256'],new['joint_state_probe']['transport_sha256'])


if __name__=='__main__':unittest.main()
