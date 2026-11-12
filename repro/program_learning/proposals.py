"""One structured Astra proposal with immutable costs and no output repair."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import time

from repro.repair.generation import (MODEL, DEFAULT_BASE_URL, MAX_REQUEST_BYTES,
    MAX_RESPONSE_BYTES, _strict_json, _usage, _body_has_secret, httpx_transport)
from .artifacts import write_new, sha, digest


def request_bytes(messages, tool):
    return json.dumps({'model':MODEL, 'reasoning_effort':'high', 'max_tokens':8192,
        'messages':messages, 'tools':[tool], 'tool_choice':{'type':'function',
        'function':{'name':tool['function']['name']}}, 'stream':False, 'n':1},
        ensure_ascii=False, allow_nan=False).encode('utf-8')


def propose(request, tool, out, ledger, validator, *, api_key=None, transport=None,
            timeout_s=300):
    """validator receives decoded arguments; accepts only fully checked proposals.

    Request bytes must be persisted/frozen by the caller before this function.
    Invalid submissions and provider failures consume the reserved model slot.
    A reported model string is routing metadata, not engine attestation.
    """
    if type(request) is not bytes or not 0 < len(request) <= MAX_REQUEST_BYTES:
        raise ValueError('proposal request byte limit')
    body=_strict_json(request.decode('utf-8'))
    if (set(body)!={'model','reasoning_effort','max_tokens','messages','tools','tool_choice','stream','n'}
            or body!=_strict_json(request_bytes(body['messages'],tool).decode('utf-8'))):
        raise ValueError('proposal request controls differ')
    if _body_has_secret(request,api_key):raise ValueError('credential in request')
    if transport is None and not api_key:raise ValueError('missing credential')
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    request_sha=hashlib.sha256(request).hexdigest()
    claim=ledger.claim('model_call',request_sha)
    write_new(out/'claim.json',claim)
    (out/'request.body.json').write_bytes(request)
    record={'schema':'program-learning-proposal-v1','request_sha256':request_sha,
        'tool_sha256':digest(tool),'generator_sha256':sha(__file__),
        'status':'unknown','http_attempts':0,'http_status':None,'tokens':None,
        'provider_usage':None,'response_model':None,'response_sha256':None,
        'error_type':None,'error_stage':None,'automatic_retries':0}
    started=time.perf_counter();stage='transport';disposition='unknown'
    try:
        send=transport or httpx_transport(DEFAULT_BASE_URL,api_key)
        record['http_attempts']=1
        status,headers,raw=send(request,timeout_s)
        record['http_status']=status
        if type(raw) is not bytes or len(raw)>MAX_RESPONSE_BYTES:
            raise ValueError('response byte limit')
        record['response_sha256']=hashlib.sha256(raw).hexdigest()
        stage='response_integrity'
        if any(k.lower()=='content-encoding' and v.strip().lower() not in ('','identity') for k,v in headers):
            raise ValueError('unexpected response encoding')
        if _body_has_secret(raw,api_key):raise ValueError('credential in response')
        (out/'response.body').write_bytes(raw)
        payload=_strict_json(raw.decode('utf-8'))
        record['response_model']=payload.get('model')
        record['provider_usage']=payload.get('usage')
        # Preserve raw reported costs even when output or status is invalid.
        try:record['tokens']=_usage(payload)
        except (ValueError,TypeError):pass
        if status!=200:raise ValueError('provider HTTP failure')
        if record['response_model']!=MODEL or record['tokens'] is None:
            raise ValueError('provider model or usage mismatch')
        stage='submission_validation';disposition='invalid_proposal'
        choices=payload['choices']
        if len(choices)!=1 or choices[0].get('finish_reason')!='tool_calls':
            raise ValueError('incomplete or ambiguous submission')
        message=choices[0]['message'];calls=message['tool_calls']
        if message.get('role')!='assistant' or len(calls)!=1 or calls[0].get('type')!='function':
            raise ValueError('one assistant function call required')
        function=calls[0]['function']
        if function['name']!=tool['function']['name']:raise ValueError('wrong proposal tool')
        submission=validator(_strict_json(function['arguments']))
        write_new(out/'submission.json',submission)
        record['submission_sha256']=sha(out/'submission.json')
        disposition='completed';record['status']='valid_proposal'
    except Exception as exc:
        record.update(status='invalid_proposal' if stage=='submission_validation' else 'provider_error',
                      error_type=type(exc).__name__,error_stage=stage)
        if disposition=='unknown':disposition='provider_error'
        # Do not archive exception text: HTTP clients may include credentials.
    finally:
        record['wall_s']=time.perf_counter()-started
        write_new(out/'result.json',record)
        ledger.settle(claim,status=disposition,evidence_sha256=sha(out/'result.json'),
            costs={'tokens':record['tokens']['total_tokens'] if record['tokens'] else None,
                   'wall_s':record['wall_s'],'http_attempts':record['http_attempts']})
    return record
