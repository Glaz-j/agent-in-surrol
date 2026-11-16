import ast
import copy
import inspect
import unittest

from repro.program_learning.artifacts import read, seal
from repro.monitor_learning import compiler as native
from repro.recovery_suffix_control_compiler import adapter
from repro.recovery_native_sources.registry import registered
from scripts.run_fresh_source_replay import MAPPING


class SourcePairAdapterTests(unittest.TestCase):
    def test_only_native_source_kind_predicate_changes(self):
        actual = inspect.getsource(adapter.compile_pair)
        self.assertEqual(actual.count('source_allowed(parent)'), 1)
        restored = actual.replace('source_allowed(parent)', "parent['kind']=='original'")
        self.assertEqual(ast.dump(ast.parse(restored)), ast.dump(ast.parse(inspect.getsource(native.compile_pair))))

    def test_exact_pair_parent_allowed_but_edited_descendant_rejected(self):
        case = read(adapter.PAIR_ROOT/'manifest.json')['cases'][0]
        parent = read(adapter.PAIR_ROOT/'prepared/inline'/(case['id']+'.json'))['program']
        self.assertTrue(adapter.source_allowed(parent))
        changed = copy.deepcopy(parent); changed.pop('sha256')
        changed['proposal_refs'][0]['path'] = 'unapproved-parent.json'
        self.assertFalse(adapter.source_allowed(seal(changed)))

    def test_original_compilation_stays_exact_and_derived_parent_hash_is_retained(self):
        case = read(adapter.PAIR_ROOT/'manifest.json')['cases'][0]
        parent = read(adapter.PAIR_ROOT/'prepared/snapshot'/(case['id']+'.json'))['program']
        changed = read(adapter.PAIR_ROOT/'prepared/inline'/(case['id']+'.json'))['program']
        pair = {'id': 'parity_test', 'rationale': 'test', 'policy_rules': [],
                'monitor_expression': 'not result.reached', 'repair_body': 'return result', 'failure_boundary': 'test'}
        ref = {'path': 'tests/test_suffix_control_compiler.py', 'sha256': 'a'*64}
        with registered(MAPPING):
            self.assertEqual(native.compile_pair(parent, pair, 'never', ref), adapter.compile_pair(parent, pair, 'never', ref))
            result = adapter.compile_pair(changed, pair, 'never', ref)
            self.assertEqual(result['program']['parent_program_sha256'], changed['sha256'])
            self.assertEqual(result['program']['max_episode_steps'], parent['max_episode_steps'])


if __name__ == '__main__': unittest.main()
