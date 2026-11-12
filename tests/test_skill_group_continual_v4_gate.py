import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import write_new, sha, seal, read
from scripts import run_skill_group_continual_v4 as runner


class CompilerPrerequisiteTests(unittest.TestCase):
    def fixture(self, root):
        run = root/'runs/skill-reachability-preflight-v1-20261113'
        manifest = seal({'implementation': {}})
        write_new(run/'manifest.json', manifest)
        write_new(run/'results.json', {'status': 'finished', 'valid_programs': 30})
        audit = {'audit_valid': True, 'complete_parity': True, 'physical_attempts': 90,
                 'invalid_executions': 0, 'model_attempts': 0, 'manifest_sha256': manifest['sha256'],
                 'results_sha256': sha(run/'results.json')}
        for field, name in (('auditor_sha256', 'report_skill_reachability_preflight.py'),
                            ('native_auditor_sha256', 'report_diagnosis_operator_factorial.py'),
                            ('evidence_auditor_sha256', 'report_skill_roles_preflight.py')):
            p = root/'scripts'/name; p.parent.mkdir(exist_ok=True); p.write_text('# fixture\n', encoding='utf-8')
            audit[field] = sha(p)
        path = root/'results/skill-reachability-preflight-v1-20261113/final-audit.json'; write_new(path, audit)
        for name in ('reachability-static-replay-001.json', 'reachability-population-diagnostic-001.json'):
            write_new(root/'results/skill-group-continual-v3-20261113'/name, {})
        return path, run

    def test_complete_audit_and_exact_provenance_are_required_before_preparation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory); self.fixture(root)
            with patch.object(runner, 'ROOT', root), patch.object(runner, 'compiler_implementation', return_value={}):
                evidence = runner.validated_compiler_evidence()
            self.assertEqual(len(evidence), 5)
            self.assertTrue(all(sha(root/p) == digest for p, digest in evidence.items()))

    def test_partial_validation_cannot_authorize_the_continual_study(self):
        with TemporaryDirectory() as directory:
            root = Path(directory); path, _ = self.fixture(root)
            audit = read(path); audit['complete_parity'] = False
            path.write_text(json.dumps(audit), encoding='utf-8')
            with patch.object(runner, 'ROOT', root), patch.object(runner, 'compiler_implementation', return_value={}):
                with self.assertRaisesRegex(ValueError, 'complete valid compiler'):
                    runner.validated_compiler_evidence()

    def test_changed_result_or_compiler_invalidates_a_prior_pass(self):
        with TemporaryDirectory() as directory:
            root = Path(directory); _, run = self.fixture(root)
            with patch.object(runner, 'ROOT', root), patch.object(runner, 'compiler_implementation', return_value={'changed': True}):
                with self.assertRaisesRegex(ValueError, 'provenance drift'): runner.validated_compiler_evidence()
            value = read(run/'results.json'); value['unverified_edit'] = True
            (run/'results.json').write_text(json.dumps(value), encoding='utf-8')
            with patch.object(runner, 'ROOT', root), patch.object(runner, 'compiler_implementation', return_value={}):
                with self.assertRaisesRegex(ValueError, 'provenance drift'): runner.validated_compiler_evidence()


if __name__ == '__main__': unittest.main()
