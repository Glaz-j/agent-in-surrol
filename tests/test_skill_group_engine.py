from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new
from repro.skill_group_learning.engine import application, COMPILED, control_parity


class GroupEngineTests(unittest.TestCase):
    def test_interface_fallback_is_explicit_and_policy_cache_cannot_cross_versions(self):
        COMPILED.clear()
        candidate = {'structure': {}, 'versions': [{'id': 'a', 'scope': 'psm'}, {'id': 'b', 'scope': 'psm'}]}
        with patch('repro.skill_group_learning.engine.compile_groups', side_effect=lambda parent, structure, versions, ref, policy: {'program': {'policy': policy}}) as compiler:
            fallback = application({'task': 'ActiveTrack'}, candidate, {'kind': 'fixed', 'version': 'a'}, {'proposal': 'test'})
            self.assertEqual(fallback['kind'], 'unsupported_interface_original_fallback')
            self.assertEqual(compiler.call_count, 0)
            a = application({'task': 'NeedlePick'}, candidate, {'kind': 'fixed', 'version': 'a'}, {'proposal': 'test'})
            b = application({'task': 'NeedlePick'}, candidate, {'kind': 'fixed', 'version': 'b'}, {'proposal': 'test'})
            self.assertNotEqual(a, b)
            self.assertEqual(compiler.call_count, 2)

    def test_success_agreement_alone_does_not_establish_noop_parity(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('original', 'observed'):
                write_new(root/name/'actions.json', [{'applied': [1]}])
                write_new(root/name/'final_state.json', {'x': 1})
            a = {'valid': True, 'result': {'success': True, 'env_steps': 1, 'public_state_queries': 0}, 'result_path': 'original/result.json'}
            b = {'valid': True, 'result': {'success': True, 'env_steps': 1, 'public_state_queries': 1}, 'result_path': 'observed/result.json'}
            ev = {'entry': [{'version': 'original'}], 'dispatch': [{'applied': False}]}
            with patch('repro.skill_group_learning.engine.pair_check'), patch('repro.skill_group_learning.engine.group_events', return_value=ev):
                self.assertTrue(control_parity(root, {'c': a}, {'c': b}))
                (root/'observed/actions.json').write_text('[{"applied":[2]}]', encoding='utf-8')
                self.assertFalse(control_parity(root, {'c': a}, {'c': b}))


if __name__ == '__main__': unittest.main()
