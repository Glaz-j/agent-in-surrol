import json
from pathlib import Path
import tempfile
import unittest

from repro.monitor_continuation.transport import NativeTerminalTransport,canonical_request
from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.program_learning.artifacts import original_program
from tests.test_monitor_evolution import NOOP


class TerminalTests(unittest.TestCase):
    def test_archived_context_ignores_only_native_elapsed_time(self):
        def request(time,state):
            view={'recent_public_outputs':[json.dumps({'stdout':state,'stderr':'','elapsed_s':time})],'checkpoint':{'step':10}}
            return json.dumps({'messages':[{'content':'system'},{'content':json.dumps(view)}],'model':'gpt-6-astra'}).encode()
        self.assertEqual(canonical_request(request(.1,'holding=False')),canonical_request(request(.2,'holding=False')))
        self.assertNotEqual(canonical_request(request(.1,'holding=False')),canonical_request(request(.1,'holding=True')))
    @classmethod
    def setUpClass(cls):
        cls.program=compile_boundaries(original_program(1,'NeedlePick'),NOOP,{'test':'terminal'})['program']

    def test_native_terminal_feedback_continues_to_finish_without_fake_checkpoints(self):
        for reason in ('terminated','truncated'):
            with self.subTest(reason=reason),tempfile.TemporaryDirectory() as d:
                t=NativeTerminalTransport(self.program,{'kind':'none','max_model_calls':0},Path(d)/'allocation',None)
                messages=[];calls=[]
                while not t.exhausted():
                    _,reply=t('',{'messages':messages},75);call=reply['choices'][0]['message']['tool_calls'][0];calls.append(call)
                    payload={'stdout':''} if len(calls)==1 else {'episode_finished':reason,'stdout':''}
                    messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps(payload)})
                self.assertEqual(calls[-1]['function']['name'],'finish')
                self.assertEqual(t.consumed,len(self.program['responses']))
                self.assertFalse(t.aborted);self.assertEqual(len(t.native_terminals),3)
                self.assertEqual(t.summary()['model_calls'],0)

    def test_missing_checkpoint_without_native_terminal_is_still_an_error(self):
        with tempfile.TemporaryDirectory() as d:
            t=NativeTerminalTransport(self.program,{'kind':'none','max_model_calls':0},Path(d)/'allocation',None)
            messages=[]
            for _ in range(2):
                _,reply=t('',{'messages':messages},75);call=reply['choices'][0]['message']['tool_calls'][0]
                messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps({'stdout':''})})
            with self.assertRaisesRegex(ValueError,'exactly one checkpoint'):t('',{'messages':messages},75)


if __name__=='__main__':unittest.main()
