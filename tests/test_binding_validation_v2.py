import unittest

from repro.recovery_binding_learning import proposal
from repro.recovery_binding_learning.validation_v2 import validate_body, revision


class BoundedGetIteration(unittest.TestCase):
    def test_actual_body_preserved_and_executed(self):
        body = '''ops = []
for binding in bindings:
    active = any([role.endswith('_x') for role in binding.get('current_roles', [])])
    ops.append('refresh' if active and context['updates_left'] > 0 and context['remaining_fraction'] > 0 else 'keep')
return ops'''
        self.assertEqual(validate_body(body), body)
        inputs = {'bindings': [{'kind': 'scalar', 'current_roles': ['target_x']}],
                  'context': {'updates_left': 1, 'remaining_fraction': 1}}
        with self.assertRaisesRegex(ValueError, 'iteration'):
            proposal.validate_body(body)
        with revision():
            self.assertEqual(proposal.evaluate(body, inputs), ['refresh'])
            inputs['bindings'][0].pop('current_roles')
            self.assertEqual(proposal.evaluate(body, inputs), ['keep'])
            inputs['context']['updates_left'] = 0
            self.assertEqual(proposal.evaluate(body, inputs), ['keep'])
        with self.assertRaisesRegex(ValueError, 'iteration'):
            proposal.validate_body(body)

    def test_unbounded_and_non_input_receivers_rejected(self):
        for iterator in (
            "context.get('current_roles', [])", "binding.get('kind', [])",
            "binding.get('current_roles', list(bindings))",
            "binding.get('current_roles', ['target_x'])",
            "binding.get('current_roles')", "ops.get('current_roles', [])",
        ):
            body = "ops = []\nfor binding in bindings:\n    active = any([bool(role) for role in " + iterator + "])\n    ops.append('keep')\nreturn ops"
            with self.subTest(iterator=iterator), self.assertRaises(ValueError):
                validate_body(body)


if __name__ == '__main__':
    unittest.main()
