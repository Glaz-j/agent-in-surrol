"""Recognize native EpisodeFinished feedback without requiring a checkpoint.

Optional archived-response playback is used only for paired implementation
validation. It makes no HTTP request and records zero newly consumed tokens.
Production use without replay_sources retains the real audited model proposer.
"""
import json
import re
from pathlib import Path
import shutil
from unittest.mock import patch

from repro.monitor_evolution.transport import BoundaryTransport,ONLINE_TOOL
from repro.program_learning.artifacts import ROOT,read,write_new,sha,digest


def canonical_request(raw):
    """Ignore only a native tool payload's final measured elapsed_s field."""
    body=json.loads(raw);view=json.loads(body['messages'][1]['content'])
    view['recent_public_outputs']=[re.sub(r'("elapsed_s"\s*:\s*)[0-9]+(?:\.[0-9]+)?(?=\s*}\s*$)',r'\g<1>0',s)
        for s in view['recent_public_outputs']]
    body['messages'][1]['content']=json.dumps(view,sort_keys=True,ensure_ascii=False)
    return body


class NativeTerminalTransport(BoundaryTransport):
    def __init__(self,*args,replay_sources=None,**kwargs):
        super().__init__(*args,**kwargs)
        self.replay_sources=None if replay_sources is None else [Path(p) for p in replay_sources]
        self.replayed=0;self.native_terminals=[]

    def _recorded_proposal(self,raw,tool,target,ledger,validator,**kwargs):
        # This function never delegates to a network transport or claims a model
        # slot. The request must match apart from native measured durations;
        # changed state, code, action choice or model settings fail closed.
        if self.replayed>=len(self.replay_sources):raise ValueError('archived model responses exhausted')
        source=self.replay_sources[self.replayed]
        original=(source/'request.body.json').read_bytes()
        if canonical_request(raw)!=canonical_request(original) or tool!=ONLINE_TOOL:raise ValueError('archived request context differs')
        result=read(source/'result.json')
        if result['status']!='valid_proposal':raise ValueError('terminal revalidation requires an accepted historical proposal')
        value=validator(read(source/'submission.json'))
        if value!=read(source/'submission.json'):raise ValueError('historical submission validation changed')
        target=Path(target);target.mkdir(parents=True,exist_ok=False)
        for name in ('request.body.json','response.body','result.json','submission.json'):
            shutil.copyfile(source/name,target/name)
        (target/'replay-request.body.json').write_bytes(raw)
        write_new(target/'replay.json',{'source':source.relative_to(ROOT).as_posix(),
            'request_sha256':sha(source/'request.body.json'),'response_sha256':sha(source/'response.body'),
            'result_sha256':sha(source/'result.json'),'submission_sha256':sha(source/'submission.json'),
            'replay_request_sha256':sha(target/'replay-request.body.json'),
            'canonical_request_sha256':digest(canonical_request(raw)),
            'ignored_context_fields':['recent_public_outputs[*].elapsed_s'],
            'new_model_calls':0,'new_tokens':0})
        self.replayed+=1
        return result

    def __call__(self,url,body,timeout_s):
        if self.last_call is not None:
            messages=[m for m in body['messages'] if m.get('role')=='tool' and m.get('tool_call_id')==self.last_call]
            if len(messages)==1:
                payload=json.loads(messages[0]['content'])
                reason=payload.get('episode_finished')
                if isinstance(reason,str) and reason and 'error' not in payload:
                    # Native Python legally omits the trailing checkpoint after
                    # termination/truncation. Dispatch remaining source cells
                    # and finish normally; their native no-op semantics remain.
                    record={'call_id':self.last_call,'checkpoint':self.pending,'reason':reason}
                    self.native_terminals.append(record)
                    write_new(self.out/'native-terminals'/f'{len(self.native_terminals)-1:03d}.json',record)
                    self.pending=None
        if self.replay_sources is None:return super().__call__(url,body,timeout_s)
        # Each physical episode runs in its own process. Only offline response
        # playback uses this scoped replacement; normal execution never does.
        with patch('repro.monitor_evolution.transport.propose',side_effect=self._recorded_proposal):
            return super().__call__(url,body,timeout_s)

    def summary(self):
        result=super().summary();result['native_terminal_boundaries']=list(self.native_terminals)
        result['replayed_model_calls']=self.replayed
        if self.replay_sources is not None:
            result['historical_replayed_tokens']=result['known_model_tokens']
            result['model_calls']=0;result['known_model_tokens']=0;result['unknown_model_costs']=0
        return result
