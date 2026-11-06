"""Read-only artifact checks, separate from the fake provider and native verdict."""
import argparse,hashlib,json
from pathlib import Path

def read(path,default=None):
    return json.loads(path.read_bytes()) if path.exists() else default

def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x] if path.exists() else []

def inspect_sse(raw):
    errors=[];events=[]
    for block in raw.decode('utf-8').split('\n\n'):
        if not block.strip():continue
        try:
            event=next(x[7:] for x in block.splitlines() if x.startswith('event: '))
            value=json.loads(next(x[6:] for x in block.splitlines() if x.startswith('data: ')))
            if value.get('type')!=event:errors.append('event_type_mismatch')
            events.append(value)
        except (ValueError,StopIteration):errors.append('malformed_sse')
    completed=[x.get('response',{}) for x in events if x.get('type')=='response.completed']
    if len(completed)!=1:errors.append('missing_or_duplicate_completed')
    for response in completed:
        if response.get('model')!='gpt-6-astra':errors.append('response_model_mismatch')
        usage=response.get('usage')
        if not isinstance(usage,dict):errors.append('missing_usage');continue
        if not all(type(usage.get(k)) is int and usage[k]>=0 for k in ('input_tokens','output_tokens','total_tokens')):
            errors.append('invalid_usage')
        elif usage['input_tokens']+usage['output_tokens']!=usage['total_tokens']:errors.append('usage_total_mismatch')
    return {'errors':errors,'completed':completed,'events':len(events)}

def schema_leaves(items,namespace=None):
    result=[]
    for item in items:
        if item.get('type')=='namespace' and namespace is None:result+=schema_leaves(item.get('tools',[]),item.get('name'))
        elif item.get('type')=='function':result.append((namespace,item['name']))
        else:raise ValueError('unexpected_schema_type')
    return result

def audit(folder):
    case=folder.name;errors=[];wire=[];requests=[]
    allowed={('mcp__pyrualean','python'),('mcp__pyrualean','finish')}|{(None,x) for x in
        ('list_mcp_resources','list_mcp_resource_templates','read_mcp_resource','request_user_input')}
    for http in sorted(folder.glob('http-*')):
        request=read(http/'request.bin',{});requests.append(request)
        record=read(http/'record.json',{})
        if record.get('http_status') not in (200,429):errors.append('unexpected_http_or_fixture_error')
        if hashlib.sha256((http/'request.bin').read_bytes()).hexdigest()!=record.get('request_sha256'):errors.append('request_hash_mismatch')
        if request.get('model')!='gpt-6-astra' or request.get('reasoning',{}).get('effort')!='high':errors.append('request_model_or_reasoning')
        leaves=schema_leaves(request.get('tools',[]))
        if set(leaves)!=allowed or len(leaves)!=6:errors.append('unexpected_actual_tool_surface')
        raw=(http/'response.bin').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=record.get('response_sha256'):errors.append('response_hash_mismatch')
        wire.append(inspect_sse(raw) if record.get('http_status')==200 else {'errors':['http_429'],'completed':[]})
    result=read(folder/'episode'/'result.json',{})
    events=lines(folder/'episode'/'codex_events.jsonl');calls=lines(folder/'episode'/'calls.jsonl')
    turns=read(folder/'episode'/'tool_turns.json',[])
    mcp=[]
    for event in events:
        item=event.get('item')
        if item:
            if item.get('type') not in ('agent_message','reasoning','mcp_tool_call','todo_list'):errors.append('unrelated_actual_tool')
            if item.get('type')=='mcp_tool_call':
                if item.get('server')!='pyrualean' or item.get('tool') not in ('python','finish'):errors.append('forbidden_auxiliary_or_mcp_call')
                if event.get('type')=='item.completed':mcp.append(item)
    resource=read(folder/'mcp-resource-audit.json',{})
    if requests:
        rr=resource.get('requests',[])
        if len(rr)!=3 or 'resources' in rr[0].get('body',{}).get('result',{}).get('capabilities',{}):errors.append('mcp_resource_capability')
        elif any(r['body'].get('error',{}).get('code')!=-32601 for r in rr[1:]):errors.append('unexpected_resource_surface')
    cleanup=read(folder/'cleanup.json',{})
    if not cleanup.get('complete'):errors.append('incomplete_cleanup')
    if (folder/'forbidden-simulation.jsonl').exists():errors.append('simulator_attempt')
    if result and (result.get('env_steps_total')!=0 or result.get('environment_success') is not False):errors.append('fake_verdict_or_steps')
    if result and result.get('planner_attempts')!=1:errors.append('planner_restart')
    codex_observed=list(folder.glob('codex-process-*.json'))
    if requests and len(codex_observed)!=1:errors.append('codex_process_count')
    if codex_observed:
        process=read(codex_observed[0])
        if process['sid']!=process['pid'] or process['pgid']!=process['pid']:errors.append('detached_session_not_verified')
    integrity=[e for row in wire for e in row['errors']]
    if case in ('success','extra_cell'):
        if integrity:errors.append('positive_wire_integrity')
        if len(requests)!=(4 if case=='success' else 5):errors.append('response_count')
        if result.get('calls')!=2 or result.get('stateful_calls')!=1:errors.append('cell_or_motion_count')
        if len([x for x in calls if x.get('stateful')])!=1:errors.append('ledger_motion_count')
        if result.get('finish',{}).get('status')!='stuck':errors.append('finish_semantics')
        if len(turns)!=(3 if case=='success' else 4):errors.append('tool_turn_count')
        if len(requests)>2:
            if 'NATIVE_MARKER 42' not in json.dumps(requests[1]['input']) or 'PERSIST_OK 42' not in json.dumps(requests[2]['input']):errors.append('persistent_feedback_missing')
        # Actual MCP result text is included verbatim (inside an input_text item) in next request.
        for n,call in enumerate(mcp):
            if n+1>=len(requests):continue
            texts=[c.get('text') for c in (call.get('result') or {}).get('content',[]) if c.get('type')=='text']
            next_text=[part.get('text') for i in requests[n+1].get('input',[]) if i.get('type')=='function_call_output'
                for part in i.get('output',[]) if isinstance(part,dict)]
            if any(t not in next_text for t in texts):errors.append('tool_output_not_verbatim_in_next_request')
        if case=='extra_cell':
            if result.get('status')!='call_budget' or len(turns)<3 or turns[2].get('ok') is not False:errors.append('extra_cell_not_rejected')
            if not any('call budget exhausted' in json.dumps(r) for r in requests[3:]):errors.append('budget_error_not_observed')
    elif case in ('rate_limit','bad_sse','incomplete_sse'):
        if len(requests)!=1 or result.get('status')!='planner_error':errors.append('negative_transport_not_terminal_without_retry')
        expected={'rate_limit':'http_429','bad_sse':'malformed_sse','incomplete_sse':'missing_or_duplicate_completed'}[case]
        if expected not in integrity:errors.append('expected_integrity_failure_missing')
    elif case in ('wrong_model','missing_usage','invalid_usage'):
        expected={'wrong_model':'response_model_mismatch','missing_usage':'missing_usage','invalid_usage':'invalid_usage'}[case]
        if len(requests)!=1 or expected not in integrity:errors.append('metadata_failure_not_detected')
    elif case.startswith('hung_'):
        guard=read(folder/'guard-result.json',{})
        if guard.get('reason')!='deadline' or not guard.get('child_reaped'):errors.append('hung_deadline_not_reaped')
        if not any(x.get('type')=='item.started' and x.get('item',{}).get('tool')=='python' for x in events):errors.append('hang_not_entered')
        if case=='hung_tool' and not (folder/'hung-entered.json').exists():errors.append('fake_tool_hang_not_entered')
        if result:errors.append('unexpected_terminal_result_after_hang')
    return dict(case=case,passed=not errors,errors=errors,http_attempts=len(requests),
        valid_synthetic_completions=sum(not r['errors'] for r in wire),wire_integrity_errors=integrity,
        native_status=result.get('status'),native_generation=result.get('generation'),
        completed_mcp_tools=[x['tool'] for x in mcp],cleanup_complete=cleanup.get('complete'),
        physical_simulation_steps=0,real_provider_calls=0,
        caveat='Synthetic mechanism validation only; missing terminal after deliberate kill is preserved, not fabricated.')

def main():
    p=argparse.ArgumentParser();p.add_argument('folders',type=Path,nargs='+');p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    report={'schema':'native-codex-fake-audit-v1','rows':[audit(f) for f in a.folders]}
    report['passed']=all(r['passed'] for r in report['rows'])
    with a.out.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report))
if __name__=='__main__':main()
