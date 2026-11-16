import unittest
from scripts.run_recovery_failure_distribution import headroom, planned


class FailureDistributionTests(unittest.TestCase):
    def test_crosses_both_scene_seeds_and_retains_all_timings(self):
        originals = [{'source': source, 'task': task, 'program': i*3+j}
                     for i, source in enumerate((100, 101))
                     for j, task in enumerate(('NeedlePick', 'PegTransfer', 'BiPegTransfer'))]
        cases = planned(originals)
        self.assertEqual(len(cases), 48)
        for c in cases:
            reference = next(r for r in cases if r['id'] == c['reference_case'])
            self.assertEqual((reference['program'], reference['seed']), (c['program'], c['seed']))
            self.assertFalse(reference['parameters']['enabled'])
        self.assertEqual({c['seed'] for c in cases if c['program'] == 5}, {52000, 52001})
        self.assertEqual(sum(c['condition_label'] == 'fault30' for c in cases), 12)

    def test_headroom_requires_complementary_successes(self):
        def row(success): return {'supported': True, 'valid': True, 'success': success}
        tables = {'a': {'x': row(True), 'y': row(False)}, 'b': {'x': row(False), 'y': row(True)}}
        self.assertEqual(headroom(tables, ('a', 'b'), ['x', 'y'])['hindsight_extra_completions'], 1)
        tables['a']['y']['success'] = True
        self.assertEqual(headroom(tables, ('a', 'b'), ['x', 'y'])['hindsight_extra_completions'], 0)

    def test_unknown_or_unsupported_is_not_fixed_failure(self):
        for key in ('supported', 'valid'):
            row = {'supported': True, 'valid': True, 'success': False}
            row[key] = False
            result = headroom({'a': {'x': row}}, ('a',), ['x'])
            self.assertFalse(result['qualified'])
            self.assertNotIn('all_fixed_failures', result)

if __name__ == '__main__': unittest.main()
