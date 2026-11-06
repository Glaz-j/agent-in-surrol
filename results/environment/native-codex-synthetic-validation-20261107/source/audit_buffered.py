"""Independent raw-evidence reconciliation for the six buffered native fixtures."""
import argparse,hashlib,json,socket
from pathlib import Path
from audit import read,lines
from buffered_guard import validate,Rejected

def audit(root):
    rows=[]
    for case in ['guard_success','guard_wrong_model','guard_missing_usage','guard_invalid_usage','guard_incomplete_sse','guard_auxiliary_call']:
        p=root/case;errors=[];positive=case=='guard_success'
        result=read(p/'episode/result.json',{});events=lines(p/'episode/codex_events.jsonl');ledger=lines(p/'episode/calls.jsonl')
        starts=[e['item'] for e in events if e.get('type')=='item.started' and e.get('item',{}).get('type')=='mcp_tool_call']
        backend=lines(p/'backend.jsonl');primitive_calls=[r for r in backend if r['name'] not in ('conclude','close','cancel')]
        guards=sorted(q for q in p.glob('guard-*') if q.is_dir());up=sorted((p/'fake-upstream').glob('http-*'))
        if len(guards)!=(4 if positive else 1) or len(up)!=len(guards):errors.append('attempt_count')
        records=[]
        for g,u in zip(guards,up):
            record=read(g/'record.json');request=(g/'request.bin').read_bytes();reply=(u/'response.bin').read_bytes()
            if request!=(u/'request.bin').read_bytes():errors.append('request_bytes_changed')
            if (g/'response.bin').read_bytes()!=reply:errors.append('response_archive_bytes_changed')
            if hashlib.sha256(reply).hexdigest()!=record['response_sha256']:errors.append('response_hash')
            try:validation=validate(reply,json.loads(request));valid=True
            except Rejected:valid=False
            if valid!=positive or record['released']!=positive:errors.append('incorrect_release_gate')
            if positive and record['released_sha256']!=hashlib.sha256(reply).hexdigest():errors.append('release_hash')
            if positive and (not record.get('response_entity_complete') or record['release_started_unix']<record['eof_received_unix']):errors.append('release_before_eof')
            records.append({k:record.get(k) for k in ('released','rejected','response_sha256','response_bytes','response_entity_complete','eof_received_unix','release_started_unix')})
        if len(starts)!=(3 if positive else 0):errors.append('unexpected_mcp_started')
        if any(s.get('server')!='pyrualean' or s.get('tool') not in ('python','finish') for s in starts):errors.append('unrelated_actual_tool')
        if len(primitive_calls)!=(2 if positive else 0):errors.append('unexpected_backend_primitive')
        if len([r for r in ledger if r.get('stateful')])!=(1 if positive else 0):errors.append('unexpected_ledger_motion')
        if result.get('status')!=('completed' if positive else 'planner_error') or result.get('planner_attempts')!=1:errors.append('native_terminal')
        if result.get('env_steps_total')!=0 or result.get('environment_success') is not False:errors.append('simulation_verdict')
        if not positive:
            envelope=read(up[0]/'response-envelope.json');call=envelope['output'][0]
            if call['type']!='function_call' or 'robo.move_to' not in call['arguments']:errors.append('negative_not_action_bearing')
        cleanup=read(p/'cleanup.json',{})
        if not cleanup.get('complete') or len(cleanup.get('ports',[]))!=3 or not all(x['closed'] for x in cleanup['ports']):errors.append('all_three_listeners_not_verified_closed')
        config=(p/'codex-home/config.toml').read_text()
        if config.count('[mcp_servers.')!=1 or '[mcp_servers.pyrualean]' not in config or 'stream_idle_timeout_ms=8000' not in config:errors.append('config_mcp_or_idle')
        rows.append(dict(case=case,passed=not errors,errors=errors,http_attempts=len(up),mcp_started=len(starts),backend_primitive_calls=len(primitive_calls),
            native_status=result.get('status'),releases=records,cleanup_complete=cleanup.get('complete')))
    return dict(schema='buffered-native-fake-audit-v1',passed=all(r['passed'] for r in rows),rows=rows,
        real_provider_calls=0,physical_simulator_steps=0,synthetic_only=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    report=audit(a.root)
    with a.out.open('x') as f:json.dump(report,f,indent=2)
    print(json.dumps(report))
