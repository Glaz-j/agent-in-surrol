"""Offline integration checks; synthetic effects never count as native data."""
import copy
import unittest
from unittest.mock import patch

from repro.program_learning.artifacts import read
from repro.recovery_joint.applicability import fit
from repro.recovery_joint.compiler import body_digest
from repro.recovery_refinement import domain
from scripts import run_recovery_refined_body_prefix as runner
from tests.test_recovery_joint import sample


class RefinementIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not runner.GEN_AUDIT.exists():
            raise unittest.SkipTest('audited refinement fixture unavailable')
        cls.objects = runner.input_objects()

    def evidence(self):
        records, samples = {}, {}
        for b in self.objects['bodies']:
            h = body_digest(b['body'])
            rows = [sample(i, str(i), 1., .2) for i in range(2)]
            for row in rows:
                row['body_sha256'] = h
            records[b['id']] = {'status': 'fitted', 'model': fit(rows, h)}
            samples[b['id']] = rows
        return records, samples

    def test_all_actual_bodies_compile_in_isolated_libraries_without_suffix_changes(self):
        records, samples = self.evidence()
        specs = domain.libraries(self.objects, records, samples)
        parents = {i: read(runner.PILOT/'parents'/f'{i}.json') for i in range(13)}
        cases = [c for c in domain.cases(parents) if c['phase'] == 'gate']
        ref = {'path': 'tests/test_recovery_refinement_integration.py', 'sha256': 'a'*64}
        simple = domain.applications(runner.PILOT, cases, self.objects, specs['simple'], ref, 'simple')
        self.assertEqual(len(self.objects['bodies']), 8)
        for arm, origins in domain.ORIGINS.items():
            expected = {b['id'] for b in self.objects['bodies'] if b['origin'] in origins}
            self.assertEqual(set(specs[arm]['body_ids']), expected)
            apps = domain.applications(runner.PILOT, cases, self.objects, specs[arm], ref, arm)
            for pid, app in apps.items():
                self.assertEqual(app['program']['candidate']['cells'][1:],
                                 simple[pid]['program']['candidate']['cells'][1:])
                self.assertEqual(app['layout'], simple[pid]['layout'])

    def test_missing_fit_is_disclosed_and_changed_body_cannot_inherit_effects(self):
        records, samples = self.evidence()
        records['matched_0']['status'] = 'incomplete_training'
        specs = domain.libraries(self.objects, records, samples)
        self.assertEqual(specs['matched_library']['kind'], 'simple')
        self.assertEqual(specs['matched_library']['missing'], ['matched_0'])
        self.assertEqual(specs['no_new_feedback_library']['kind'], 'portfolio')
        records, samples = self.evidence()
        altered = copy.deepcopy(self.objects)
        next(b for b in altered['bodies'] if b['id'] == 'matched_0')['body'] = 'return result'
        specs = domain.libraries(altered, records, samples)
        with self.assertRaises(ValueError):
            domain.applications(runner.PILOT, [{'program': 0}], altered,
                                specs['matched_library'], {}, 'matched_library')

    def test_inherited_parent_or_body_mutation_fails_before_new_native_execution(self):
        real_sha = runner.sha
        for rel in ('objects.json', 'parents/0.json', 'parents/12.json'):
            target = runner.PILOT/rel
            with patch.object(runner, 'sha', side_effect=lambda p: '0'*64 if p == target else real_sha(p)):
                with self.assertRaisesRegex(ValueError, 'inherited pilot input changed'):
                    runner.verify_pilot_inputs()


if __name__ == '__main__':
    unittest.main()
