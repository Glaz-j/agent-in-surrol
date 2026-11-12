"""Use only publicly observed feature support to abstain from extrapolation."""
import copy
import json

from repro.monitor_continuation.transport import NativeTerminalTransport
from repro.monitor_evolution.transport import parse_checkpoint
from repro.program_learning.artifacts import write_new,digest
from .learning import supported


class FactorialTransport(NativeTerminalTransport):
    def __call__(self,url,body,timeout_s):
        original=self.policy
        if original['kind']=='learned' and self.pending is not None and self.last_call is not None:
            msgs=[m for m in body['messages'] if m.get('role')=='tool' and m.get('tool_call_id')==self.last_call]
            if len(msgs)==1:
                payload=json.loads(msgs[0]['content'])
                if 'episode_finished' not in payload and 'error' not in payload:
                    point=parse_checkpoint(msgs[0]['content'])
                    if point['allowed']:
                        accepted={a:b for a,b in original['coefficients'].items()
                            if supported(original['support'][a],point['features'])
                            and (a!='model' or len(self.model_results)<original['max_model_calls'])
                            and (a!='refresh' or point['features'][7]>.5)}
                        if accepted:self.policy={**original,'coefficients':accepted}
                        else:self.policy={'kind':'fixed','action':'check','max_model_calls':original['max_model_calls']}
                        write_new(self.out/'support'/f'{point["index"]:03d}.json',{
                            'checkpoint':point['index'],'features_sha256':digest(point['features']),
                            'supported_actions':sorted(accepted),'fallback':not bool(accepted)})
        try:return super().__call__(url,body,timeout_s)
        finally:self.policy=original
