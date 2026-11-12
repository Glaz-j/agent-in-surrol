"""Exercise the production V4 validator on the unchanged exposed rejection."""
import hashlib
import json
from pathlib import Path
import unittest

from repro.skill_group_reachable.continual import validate_update

ROOT = Path(__file__).resolve().parents[1]


class ReachablePopulationTests(unittest.TestCase):
    def test_original_population_passes_without_rewriting_contract_or_candidate(self):
        def read(p): return json.loads(p.read_text(encoding='utf-8'))
        diagnostic=read(ROOT/'results/skill-group-continual-v3-20261113/reachability-population-diagnostic-001.json')
        for name, digest in diagnostic['inputs'].items():
            self.assertEqual(hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),digest)
        base=ROOT/'runs/skill-group-continual-v3-20261113'
        proposal=base/'search/order0/joint/stage2'
        view=read(proposal/'view.json')
        value=json.loads(read(proposal/'proposal/response.body')['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
        before=json.dumps(value,sort_keys=True)
        parents={i:read(base/'parents'/f'{i}.json') for i in range(3,9)}
        validate_update(value, parents,
            {'candidate':view['current_candidate'],'policy':view['current_policy']},
            'joint', {'candidate_ids':view['reserved_candidate_ids'],'version_ids':view['reserved_version_ids']},
            candidate_prefix='o0_joint_s2_')
        self.assertEqual(json.dumps(value,sort_keys=True),before)


if __name__ == '__main__': unittest.main()
