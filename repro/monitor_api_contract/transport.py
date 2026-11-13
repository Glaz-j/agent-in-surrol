"""Isolated online API-documentation treatment; frozen execution logic is retained.

The copied dispatcher differs only in the system text source and in looking up
its proposer through the original module so native archived-replay hooks work.
No API argument is rewritten, no extra request is retried, and failures retain
the original accounting and calibration semantics.
"""
import hashlib
import json

import repro.code_as_action
from pyrualean.prompt import api_reference
from repro.code_as_action.surrol_adapter import SurrolRobot
from repro.monitor_evolution import transport as base_transport
from repro.monitor_evolution.transport import (
    BoundaryTransport, ONLINE_SYSTEM, ONLINE_TOOL, parse_checkpoint, select_action,
)
from repro.monitor_evolution.checkpoints import online_cell
from repro.monitor_continuation.transport import NativeTerminalTransport
from repro.monitor_factorial.transport import FactorialTransport
from repro.program_learning.proposals import request_bytes
from repro.program_learning.artifacts import write_new, digest, read, sha


def online_system(mode):
    if mode == 'abbreviated':
        return ONLINE_SYSTEM
    if mode != 'native':
        raise ValueError('unknown API contract treatment')
    prefix, marker, _ = ONLINE_SYSTEM.partition('PSM API:')
    if not marker:
        raise ValueError('frozen online prompt boundary changed')
    reference = api_reference(SurrolRobot)
    if '(0, 0.01 * world_scale]' not in reference:
        raise ValueError('native step-bound documentation missing')
    return (prefix + 'The following API reference is generated from the native robot class. '
            'Follow its argument ranges, units, return types and termination rules. '
            'The local-body and namespace restrictions above still apply.\n\n' + reference)


class ContractBoundaryTransport(BoundaryTransport):
    def __init__(self, *args, contract_mode='native', **kwargs):
        self.online_system = online_system(contract_mode)
        self.contract_mode = contract_mode
        super().__init__(*args, **kwargs)
        write_new(self.out/'api-contract.json', {
            'mode': contract_mode, 'system_text': self.online_system,
            'system_sha256': hashlib.sha256(self.online_system.encode('utf-8')).hexdigest(),
            'source': 'pyrualean.prompt.api_reference(SurrolRobot)' if contract_mode == 'native' else 'frozen ONLINE_SYSTEM',
            'argument_rewriting': False, 'extra_model_retries': 0,
        })

    def __call__(self,url,body,timeout_s):
        del url
        if self.exhausted():raise RuntimeError('native source sequence exhausted')
        messages=body['messages']
        if self.last_call is not None:
            tools=[m for m in messages if m.get('role')=='tool' and m.get('tool_call_id')==self.last_call]
            if len(tools)!=1:raise ValueError('missing/duplicated native tool feedback')
            payload=json.loads(tools[0]['content'])
            if 'error' in payload:return self._abort('native_python_error')
        if self.pending is not None:
            point=parse_checkpoint(tools[0]['content'])
            expected=self.pending;self.pending=None
            if point['index']!=expected:raise ValueError('checkpoint/source order differs')
            action,reason=select_action(self.policy,point,len(self.model_results))
            decision={'checkpoint':point,'action':action,'reason':reason,'public_feedback_sha256':digest(tools[0])}
            self.points.append(decision);write_new(self.out/'decisions'/f'{point["index"]:03d}.json',decision)
            if action in ('check','refresh','repair'):
                return self._python('ev_intervene('+repr(action)+')','intervention',{'checkpoint':point['index'],'action':action})
            if action=='model':
                public=[m['content'] for m in messages if m.get('role')=='tool' and 'stdout' in json.loads(m['content'])]
                view={'checkpoint':point,'source_program':self.public_program,
                    'continuation_source_cells':self.public_program[max(0,self.consumed-1):],
                    'recent_public_outputs':[s[-6000:] for s in public[-2:]],
                    'feedback_truncated':any(len(s)>6000 for s in public[-2:]) or len(public)>2}
                raw=request_bytes([{'role':'system','content':self.online_system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],ONLINE_TOOL)
                dest=self.out/'models'/str(len(self.model_results))
                def validate(value):
                    if type(value) is not dict or set(value)!={'rationale','repair_body'} or not isinstance(value['rationale'],str) or not value['rationale'].strip():raise ValueError('online proposal fields')
                    online_cell(self.program,value['repair_body']);return value
                result=base_transport.propose(raw,ONLINE_TOOL,dest,self.ledger,validate,api_key=self.api_key,
                    timeout_s=min(timeout_s,self.model_timeout_s),transport=self.model_transport)
                self.model_results.append(result)
                if result['status']=='valid_proposal':
                    cell=online_cell(self.program,read(dest/'submission.json')['repair_body'])
                    write_new(dest/'executable.json',{'code':cell,'submission_sha256':sha(dest/'submission.json')})
                    return self._python(cell,'model_repair',{'checkpoint':point['index'],'proposal_result_sha256':sha(dest/'result.json')})
                # A rejected model request consumes its budget; execute the
                # existing continuation rather than injecting a hand patch.
        message=self.responses[self.consumed];source_index=self.consumed;self.consumed+=1
        calls=message.get('tool_calls',[])
        if len(calls)!=1:raise ValueError('one native call per compiled response required')
        if calls[0]['function']['name']=='python' and source_index>0:self.pending=source_index-1
        return self._response(message,'source',{'source_response_index':source_index})


class ContractTerminalTransport(NativeTerminalTransport, ContractBoundaryTransport):
    """Keep the frozen native terminal/replay wrapper around the new dispatcher."""


class ContractFactorialTransport(FactorialTransport, ContractTerminalTransport):
    """Keep frozen feature support and action selection; vary online API text only."""
