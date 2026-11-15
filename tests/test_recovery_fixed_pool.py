import copy
import unittest

from repro.program_learning.artifacts import ROOT, read
from repro.recovery_search.fixed_pool import program_pool, condition_pool, replay


class FixedPoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prior = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
        cls.pool = read(cls.prior/'pools/0.json')
        cls.design = condition_pool(cls.pool)

    def observations(self):
        return {c['id']: {'candidate': c['id'], 'valid': True, 'score': float(i % 5), 'cost': 80.+i}
                for i, c in enumerate(self.design['conditions'])}

    def test_pool_uses_all_both_search_branches_without_outcome_selection(self):
        values = program_pool(self.prior, ROOT)
        self.assertEqual(len(values), 9)
        self.assertEqual(sum(v['origin']['branch'] == 'A' for v in values), 4)
        self.assertEqual(sum(v['origin']['branch'] == 'random_search' for v in values), 4)
        self.assertEqual(sum(v['origin']['branch'] == 'seed' for v in values), 1)

    def test_design_is_order_independent_and_preserves_warm_cases(self):
        self.assertEqual(self.design, condition_pool(list(reversed(self.pool))))
        self.assertEqual(len(self.design['conditions']), 12)
        self.assertEqual([c['id'] for c in self.design['conditions'][:3]], self.design['warm_ids'])
        labelled = copy.deepcopy(self.pool)
        for i, c in enumerate(labelled):
            c['outcome_not_an_input'] = float(i)
        self.assertEqual([c['id'] for c in self.design['conditions']],
                         [c['id'] for c in condition_pool(labelled)['conditions']])

    def test_unrevealed_outcomes_do_not_affect_acquisition(self):
        observations = self.observations()
        before = copy.deepcopy(observations)
        result = replay(self.design, observations, mode='adaptive', random_seed=27101, horizon=50)
        self.assertEqual(observations, before)
        observed = {h['candidate'] for h in result['revealed_history']}
        for cid, row in observations.items():
            if cid not in observed:
                row.update(score=4., cost=1.)
        repeated = replay(self.design, observations, mode='adaptive', random_seed=27101, horizon=50)
        self.assertEqual(result, repeated)
        self.assertEqual(result['revealed_pairs'], 6)
        self.assertEqual(len({d['selected'] for d in result['decisions']}), 3)

    def test_random_replay_reproducibility_and_invalid_label_retention(self):
        observations = self.observations()
        for row in observations.values():
            row.update(valid=False, score=None, cost=None)
        a = replay(self.design, observations, mode='random', random_seed=27101, horizon=50)
        b = replay(self.design, observations, mode='random', random_seed=27101, horizon=50)
        self.assertEqual(a, b)
        self.assertEqual(a['new_invalid_labels'], 3)
        self.assertEqual(a['revealed_unknown_cost_pairs'], 6)
        self.assertEqual(a['revealed_pairs'], 6)

    def test_missing_bank_entries_and_overbudget_queries_are_rejected(self):
        observations = self.observations()
        with self.assertRaises(ValueError):
            replay(self.design, {}, mode='random', random_seed=1, horizon=50)
        with self.assertRaises(ValueError):
            replay(self.design, observations, mode='adaptive', random_seed=1, horizon=50, rounds=10)


if __name__ == '__main__': unittest.main()
