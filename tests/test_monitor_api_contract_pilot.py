import json
from pathlib import Path
import tempfile
import unittest

from scripts.report_monitor_api_contract_pilot import repair_errors


def call(identity, code):
    return {'role': 'assistant', 'tool_calls': [{'id': identity, 'function': {
        'name': 'python', 'arguments': json.dumps({'code': code})}}]}


def response(identity, payload):
    return {'role': 'tool', 'tool_call_id': identity, 'content': json.dumps(payload)}


class RepairErrorTests(unittest.TestCase):
    def classify(self, transcript):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root/'native_runtime').mkdir()
            (root/'native_runtime/messages.json').write_text(json.dumps(transcript), encoding='utf-8')
            return repair_errors(root)

    def test_only_generated_repair_exceptions_are_attributed_to_repair(self):
        result = self.classify([
            call('source', 'print(robo.state())'), response('source', {'exception': 'source failure'}),
            call('repair', 'def ev_model_repair():\n    return\nev_model_repair()'),
            response('repair', {'stdout': '', 'exception': 'ToolError: step_clip must be in (0, 0.05], got 0.1'}),
        ])
        self.assertTrue(result['evidence_available'])
        self.assertEqual(len(result['errors']), 1)
        self.assertEqual(result['errors'][0]['call_id'], 'repair')
        self.assertEqual(result['errors'][0]['category'], 'step_clip_bound')

    def test_terminal_success_is_distinct_from_exception_and_missing_evidence(self):
        result = self.classify([call('repair', 'def ev_model_repair():\n    return\nev_model_repair()'),
                                response('repair', {'episode_finished': 'terminated', 'stdout': ''})])
        self.assertEqual(result, {'evidence_available': True, 'errors': []})
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(repair_errors(Path(directory)), {'evidence_available': False, 'errors': []})


if __name__ == '__main__': unittest.main()
