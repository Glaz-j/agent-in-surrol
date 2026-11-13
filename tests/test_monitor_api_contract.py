import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from repro.monitor_api_contract.transport import ContractFactorialTransport, online_system
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.monitor_evolution.transport import ONLINE_SYSTEM
from repro.monitor_factorial.transport import FactorialTransport
from repro.program_learning.artifacts import original_program
from repro.program_learning.budget import BudgetLedger
from tests.test_monitor_evolution import NOOP, point


class ApiContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = compile_boundaries(original_program(1, 'NeedlePick'), NOOP,
                                        {'test': 'api-contract'})['program']

    def advance(self, transport):
        messages = []
        for _ in range(2):
            _, reply = transport('', {'messages': messages}, 75)
            call = reply['choices'][0]['message']['tool_calls'][0]
            messages.append({'role': 'tool', 'tool_call_id': call['id'],
                             'content': json.dumps({'stdout': ''})})
        messages[-1]['content'] = json.dumps({'stdout': 'EVOLUTION_CHECKPOINT ' + json.dumps(point())})
        return messages

    def test_native_reference_contains_motion_bound_and_native_return_contract(self):
        system = online_system('native')
        self.assertIn('(0, 0.01 * world_scale]', system)
        self.assertIn('angle_reached', system)
        self.assertIn('EpisodeFinished', system)
        self.assertIn('No reset or replay', system)
        self.assertEqual(online_system('abbreviated'), ONLINE_SYSTEM)
        with self.assertRaises(ValueError):
            online_system('unknown')

    def test_only_system_text_changes_and_actual_request_is_archived(self):
        outputs = []
        for klass, options in ((FactorialTransport, {}),
                               (ContractFactorialTransport, {'contract_mode': 'abbreviated'}),
                               (ContractFactorialTransport, {'contract_mode': 'native'})):
            for repair_body in ('state = robo.state()\nprint(state)', 'print(robo._backend)'):
                with self.subTest(klass=klass.__name__, options=options, body=repair_body), tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    ledger = BudgetLedger(root/'budget', {'model_call': 1, 'rollout': 0}, owner='test', create=True)
                    seen = []

                    def provider(raw, timeout):
                        seen.append(raw)
                        response = {'model': 'gpt-6-astra',
                                    'usage': {'prompt_tokens': 10, 'completion_tokens': 5, 'total_tokens': 15},
                                    'choices': [{'finish_reason': 'tool_calls', 'message': {'role': 'assistant',
                                        'tool_calls': [{'type': 'function', 'function': {
                                            'name': 'submit_online_repair',
                                            'arguments': json.dumps({'rationale': 'test', 'repair_body': repair_body})}}]}}]}
                        return 200, [], json.dumps(response).encode()

                    transport = klass(self.program, {'kind': 'probe', 'checkpoint': 0, 'action': 'model', 'max_model_calls': 1},
                                      root/'allocation', ledger, model_transport=provider, **options)
                    messages = self.advance(transport)
                    _, reply = transport('', {'messages': messages}, 75)
                    self.assertEqual(len(seen), 1)
                    self.assertEqual((root/'allocation/models/0/request.body.json').read_bytes(), seen[0])
                    self.assertEqual(ledger.summary()['consumed'], {'model_call': 1, 'rollout': 0})
                    self.assertEqual(ledger.summary()['unsettled'], 0)
                    self.assertEqual(transport.summary()['known_model_tokens'], 15)
                    expected = 'invalid_proposal' if '_backend' in repair_body else 'valid_proposal'
                    self.assertEqual(transport.model_results[0]['status'], expected)
                    request = json.loads(seen[0])
                    if options.get('contract_mode') == 'native':
                        archived = json.loads((root/'allocation/api-contract.json').read_text())
                        self.assertEqual(archived['system_text'], request['messages'][0]['content'])
                        self.assertEqual(archived['system_sha256'], hashlib.sha256(archived['system_text'].encode()).hexdigest())
                        self.assertIn('(0, 0.01 * world_scale]', request['messages'][0]['content'])
                    outputs.append((request, reply['choices'][0]['message'], transport.consumed))
        for index in (0, 1):
            self.assertEqual(outputs[index], outputs[index + 2])
            old = copy.deepcopy(outputs[index][0])
            new = copy.deepcopy(outputs[index + 4][0])
            old['messages'][0]['content'] = new['messages'][0]['content']
            self.assertEqual(old, new)
            self.assertEqual(outputs[index][1:], outputs[index + 4][1:])

    def test_terminal_feedback_still_preserves_pending_source_and_finish(self):
        for mode in ('abbreviated', 'native'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as directory:
                transport = ContractFactorialTransport(self.program, {'kind': 'none', 'max_model_calls': 0},
                                                       Path(directory)/'allocation', None, contract_mode=mode)
                messages = []
                while not transport.exhausted():
                    _, reply = transport('', {'messages': messages}, 75)
                    call = reply['choices'][0]['message']['tool_calls'][0]
                    payload = {'stdout': ''} if not messages else {'episode_finished': 'terminated', 'stdout': ''}
                    messages.append({'role': 'tool', 'tool_call_id': call['id'], 'content': json.dumps(payload)})
                self.assertEqual(call['function']['name'], 'finish')
                self.assertEqual(transport.consumed, len(self.program['responses']))
                self.assertFalse(transport.aborted)
                self.assertEqual(transport.summary()['model_calls'], 0)
                self.assertTrue(transport.native_terminals)

    def test_unsupported_features_keep_original_paid_check_fallback(self):
        features = point()['features']
        policy = {'kind': 'learned', 'coefficients': {'model': [1.] + [0.] * 9},
                  'support': {'model': {'lower': [9.] * 9, 'upper': [10.] * 9, 'margins': [0.] * 9}},
                  'threshold': 0., 'max_model_calls': 1}
        self.assertEqual(len(features), 9)
        with tempfile.TemporaryDirectory() as directory:
            transport = ContractFactorialTransport(self.program, policy, Path(directory)/'allocation', None)
            messages = self.advance(transport)
            _, reply = transport('', {'messages': messages}, 75)
            code = json.loads(reply['choices'][0]['message']['tool_calls'][0]['function']['arguments'])['code']
            self.assertEqual(code, "ev_intervene('check')")
            self.assertEqual(transport.policy, policy)
            self.assertEqual(transport.summary()['model_calls'], 0)


if __name__ == '__main__':
    unittest.main()
