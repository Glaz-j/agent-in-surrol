import ast
import copy
import unittest

import repro.code_as_action
from repro.efficiency import ROOT
from repro.offline.bundle import read
from repro.repair.candidate import verify_source_parent
from repro.joint.suite import transform


class JointCandidates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle=read(ROOT / "results/offline-source-20261107/fixed-cells-seed0.json")
        cls.parent=read(ROOT / "runs/efficiency-generation-v1-20261112/attempts/PegTransfer_profile_r0/generation/candidate.json")

    def test_chain_cannot_skip_generated_parent(self):
        child,_=transform(self.parent,1.30)
        verify_source_parent(child,self.bundle,ancestors=[self.parent])
        with self.assertRaises(ValueError):
            verify_source_parent(child,self.bundle,ancestors=[])

    def test_only_motion_step_clip_changes(self):
        child,changes=transform(self.parent,1.15)
        self.assertGreater(changes,0)
        def normalized(code):
            tree=ast.parse(code)
            for node in ast.walk(tree):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and node.func.value.id=="robo" and node.func.attr in ("move_to","move_to_both"):
                    node.keywords=[k for k in node.keywords if k.arg!="step_clip"]
            return ast.dump(tree)
        for original,derived in zip(self.parent["cells"],child["cells"]):
            self.assertEqual(normalized(original["code"]),normalized(derived["code"]))

    def test_source_immutable_and_factor_frozen(self):
        original=copy.deepcopy(self.parent)
        transform(self.parent,1.30)
        self.assertEqual(original,self.parent)
        with self.assertRaises(ValueError):
            transform(self.parent,2)


if __name__=="__main__":
    unittest.main()
