import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from repro.program_learning.artifacts import ROOT, read, write_new, sha
from repro.program_learning.budget import BudgetLedger
from repro.monitor_learning.learning import runtime_valid
from scripts import resume_recovery_independent_search as resume
from scripts.resume_recovery_independent_search import write_equal, ReplayPath, missing_process_record


class SearchResumptionTests(unittest.TestCase):
    def test_equal_json_replay_never_changes_existing_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'record.json'
            write_new(path, {'x': [1, 2]})
            before = sha(path)
            write_equal(path, {'x': [1, 2]})
            self.assertEqual(sha(path), before)
            with self.assertRaisesRegex(ValueError, 'differs'):
                write_equal(path, {'x': [2, 1]})
            self.assertEqual(sha(path), before)

    def test_only_identical_planned_request_can_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            path = ReplayPath(directory)/'request.planned.json'
            path.write_bytes(b'original request')
            with path.open('xb') as stream:
                stream.write(b'original request')
            with self.assertRaisesRegex(ValueError, 'bytes differ'):
                with path.open('xb') as stream:
                    stream.write(b'another request')
            self.assertEqual(path.read_bytes(), b'original request')
            other = ReplayPath(directory)/'response.body'
            other.write_bytes(b'original response')
            with self.assertRaises(FileExistsError):
                other.open('xb')

    def test_numeric_history_keys_follow_json_representation_without_rewriting(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'histories.json'
            value = {0: [{'valid': True, 'score': 0.0}], 1: []}
            write_new(path, value)
            before = sha(path)
            write_equal(path, value)
            self.assertEqual(sha(path), before)
            with self.assertRaisesRegex(ValueError, 'differs'):
                write_equal(path, {0: [{'valid': 1, 'score': 0.0}], 1: []})
            with self.assertRaisesRegex(ValueError, 'differs'):
                write_equal(path, {0: [{'valid': True, 'score': 1.0}], 1: []})
            self.assertEqual(sha(path), before)

    def test_actual_seed_history_reconstructs_without_a_native_trial(self):
        out = ROOT/'runs/recovery-independent-search-v1-20261115'
        target = out/'learning/seed/histories.json'
        if not target.exists():
            self.skipTest('recorded seed history unavailable')
        manifest = read(out/'manifest.json')
        histories = {i: [] for i in range(3)}
        for case in manifest['cases']:
            if case['split'] != 'development':
                continue
            pair_path = out/'acquisition/seed/warm'/case['id']/'pair.json'
            pair = read(pair_path)
            histories[case['program']].append({'candidate': case['condition'], **pair['evidence'],
                'pair_path': pair_path.relative_to(out).as_posix(), 'pair_sha256': sha(pair_path)})
        self.assertNotEqual(read(target), histories)
        before = sha(target)
        write_equal(target, histories)
        self.assertEqual(sha(target), before)

    def test_complete_inner_result_cannot_certify_an_unobserved_exit(self):
        process = missing_process_record('a'*64)
        result = {'status': 'completed', 'error': None}
        self.assertFalse(runtime_valid(Path('does-not-need-to-exist'), result, process))
        self.assertIsNone(process['wall_s'])
        self.assertIsNone(process['timed_out'])
        self.assertNotEqual(process['exit_code'], 0)

    def test_recorded_native_trial_is_reused_without_a_claim_or_execution(self):
        out = ROOT/'runs/recovery-independent-search-v1-20261115'
        if not (out/'matrices/parity/original.json').exists():
            self.skipTest('recorded native fixture unavailable')
        manifest = read(out/'manifest.json')
        config = resume.runner.execution_config(manifest, 'shared')
        spec = manifest['budget_specs']['shared']
        ledger = BudgetLedger(out/'budgets/shared', spec['limits'], owner=spec['owner'])
        case = next(c for c in manifest['cases'] if c['split'] == 'development')
        app = read(out/'applications/parity/original'/f"{case['program']}.json")
        before = ledger.summary()
        with patch.object(resume, 'ORIGINAL_EXECUTE', side_effect=AssertionError('duplicate native attempt')):
            row = resume.existing_row(out, config, case, 'parity/original', app['program'], None, ledger)
        self.assertEqual(row, read(out/'matrices/parity/original.json')[case['id']])
        self.assertEqual(ledger.summary(), before)

    def test_recorded_proposal_is_reused_without_network_or_additional_cost(self):
        out = ROOT/'runs/recovery-independent-search-v1-20261115'
        proposal = out/'search/r0/matched_random/round0/proposal'
        if not (proposal/'result.json').exists():
            self.skipTest('recorded proposal fixture unavailable')
        manifest, seed = read(out/'manifest.json'), read(out/'seed-candidate.json')
        spec = manifest['budget_specs']['r0/matched_random']
        ledger = BudgetLedger(out/'budgets/r0/matched_random', spec['limits'], owner=spec['owner'])
        before = ledger.summary()
        request = (proposal/'request.body.json').read_bytes()
        used = resume.runner.proposal_ids(seed, [], 0)
        validate = lambda value: resume.runner.validate_population(value, used_ids=used)
        with patch.object(resume, 'ORIGINAL_PROPOSE', side_effect=AssertionError('duplicate model request')):
            result = resume.existing_proposal(request, resume.runner.TOOL, proposal, ledger, validate)
            with self.assertRaisesRegex(ValueError, 'request or ownership'):
                resume.existing_proposal(request+b' ', resume.runner.TOOL, proposal, ledger, validate)
        self.assertEqual(result, read(proposal/'result.json'))
        self.assertEqual(ledger.summary(), before)


if __name__ == '__main__':
    unittest.main()
