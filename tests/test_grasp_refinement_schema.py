import copy
import json
import unittest
import jsonschema

from repro.recovery_grasp_refinement_v2.feedback import TOOL
from repro.recovery_grasp_synthesis.proposal import TOOL as ORIGINAL_TOOL


class IdentifierSchemaIsolation(unittest.TestCase):
    def test_long_executable_code_allowed_but_long_identifier_rejected(self):
        schema = json.loads(json.dumps(TOOL))['function']['parameters']
        entry = {'id': 'valid_id', 'rationale': 'Full prose with spaces. '*10,
            'monitor_expression': 'state.holding and budget > 10 and not result.terminated',
            'repair_body': 'if state.holding:\n    return result\nreturn result',
            'failure_boundary': 'Long explanation of physical limitations. '*10}
        value = {'programs': [entry, {**entry, 'id': 'another_id'}]}
        jsonschema.validate(value, schema)
        bad = copy.deepcopy(value); bad['programs'][0]['id'] = 'x'*41
        with self.assertRaises(jsonschema.ValidationError): jsonschema.validate(bad, schema)

    def test_property_mutation_does_not_change_other_fields_or_original(self):
        before = copy.deepcopy(ORIGINAL_TOOL)
        copied = copy.deepcopy(TOOL)
        fields = copied['function']['parameters']['properties']['programs']['items']['properties']
        fields['id']['maxLength'] = 1
        for name, field in fields.items():
            if name != 'id':
                self.assertNotIn('maxLength', field)
                self.assertNotIn('pattern', field)
        self.assertEqual(before, ORIGINAL_TOOL)


if __name__ == '__main__': unittest.main()
