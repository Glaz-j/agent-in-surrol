"""Read-only post-run diagnostic for the frozen one-case native preflight.

No runtime/simulator imports, network calls, process control, or credential reads.
Only this new audit output is written; original artifacts are never modified.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re

ROOT = Path('/home/robotics/projects/pyrua-native-surrol-preflight/needlereach-seed0-native-v1')
REPO = Path('/mnt/e/so101/project_trials/pyrua-surrol')
OWNER = REPO/'_internal/native_codex_live/owners/needlereach-seed0-native-v1'
PLAN = '0a65ba674ad736f5033803225a1dc66b05ee2ce298d077f4ec4cd3b9e6e22506'

def sha(raw): return hashlib.sha256(raw).hexdigest()
def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def strict(raw):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError('duplicate_json_key')
            result[k]=v
        return result
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite_json')))
def read(path): return strict(path.read_bytes())
def lines(path): return [strict(x) for x in path.read_bytes().splitlines() if x]
def leaves(items,namespace=None):
    out=[]
    for item in items:
        if item.get('type')=='namespace' and namespace is None: out+=leaves(item['tools'],item['name'])
        elif item.get('type')=='function': out.append((namespace,item['name']))
        else: raise ValueError('unapproved_tool_schema_type')
    return out
def events(raw):
    result=[];ended=False
    for block in raw.decode('utf-8').replace('\r\n','\n').split('\n\n'):
        if not block.strip(): continue
        kind=None;data=[]
        for line in block.splitlines():
            if not line or line.startswith(':'): continue
            key,sep,value=line.partition(':')
            if not sep: raise ValueError('malformed_sse')
            value=value[1:] if value.startswith(' ') else value
            if key=='event':
                if kind is not None: raise ValueError('duplicate_sse_event')
                kind=value
            elif key=='data': data.append(value)
            elif key not in ('id','retry'): raise ValueError('unknown_sse_field')
        if not data: continue
        value='\n'.join(data)
        if value=='[DONE]':
            if ended: raise ValueError('duplicate_done')
            ended=True;continue
        if ended: raise ValueError('data_after_done')
        obj=strict(value)
        if kind not in (None,obj['type']): raise ValueError('sse_event_mismatch')
        result.append(obj)
    return result

def audit():
    failures=[];evidence={};checks=0
    def check(ok,label):
        nonlocal checks
        checks+=1
        if not ok: failures.append(label)
    def bind(path,label): evidence[label]=sha(path.read_bytes())
    plan=read(ROOT/'plan.json');identity=plan['identity'];contract=identity['contract']
    check(sha(canonical(identity))==plan['plan_sha256']==PLAN,'plan_identity')
    source_count=0
    for base,mapping in [(REPO,identity['sources']),(REPO/'_internal/native_codex_live',identity['implementation']),
                         (Path(identity['surrol']['root']),identity['surrol']['files'])]:
        for name,expected in mapping.items():
            source_count+=1;check(sha((base/name).read_bytes())==expected,'source_hash:'+name)
    for name in ('codex_binary','catalog','protocol_document','bridge_cancellation_proof','owner_lifecycle_proof'):
        entry=identity[name];check(sha(Path(entry['path']).read_bytes())==entry['sha256'],'frozen_identity:'+name)
    native=read(ROOT/'episode/result.json');turns=read(ROOT/'episode/tool_turns.json');ledger=lines(ROOT/'episode/calls.jsonl')
    codex=lines(ROOT/'episode/codex_events.jsonl');started=[];completed=[]
    for ev in codex:
        item=ev.get('item') or {}
        if item:
            check(item['type'] in ('agent_message','reasoning','mcp_tool_call','todo_list'),'native_unrelated_tool')
        if item.get('type')=='mcp_tool_call':
            check(item.get('server')=='pyrualean' and item.get('tool') in ('python','finish'),'native_forbidden_tool')
            if ev['type']=='item.started': started.append(item)
            if ev['type']=='item.completed': completed.append(item)
    check([x['id'] for x in started]==[x['id'] for x in completed],'native_call_lifecycle')
    check([x['tool'] for x in completed]==['python','finish'],'native_actual_calls')
    check(all(x.get('status')=='completed' and x.get('error') is None for x in completed),'native_call_errors')
    allowed={('mcp__pyrualean','python'),('mcp__pyrualean','finish')}|{(None,x) for x in identity['approved_exposed_auxiliary_schemas']}
    bridge={}
    for folder in (ROOT/'bridge-audit').iterdir():
        request=read(folder/'request.json');key=request['body_sha256']
        check(key not in bridge,'duplicate_bridge_request')
        bridge[key]=(folder,request,read(folder/'execution.json'))
    http=[];requests=[];wire_calls=[];totals=dict(input_tokens=0,cached_input_tokens=0,output_tokens=0,reasoning_output_tokens=0,total_tokens=0)
    for index,folder in enumerate(sorted((ROOT/'guard').glob('guard-*')),1):
        rawreq=(folder/'request.bin').read_bytes();raw=(folder/'response.bin').read_bytes();request=strict(rawreq);record=read(folder/'record.json')
        requests.append(request);sse=events(raw)
        check(record['index']==index and record['request_sha256']==sha(rawreq),'guard_request_hash')
        check(record['response_sha256']==record['released_sha256']==sha(raw),'guard_response_hash')
        check(record['response_bytes']==len(raw) and record['request_bytes']==len(rawreq),'guard_sizes')
        check(record['released'] is True and record['response_entity_complete'] is True and record['upstream_status']==200,'guard_release')
        check(record['release_started_unix']>=record['eof_received_unix'],'release_after_eof')
        check(request['model']=='gpt-6-astra' and request['reasoning']['effort']=='high' and request['stream'] is True,'request_model_parameters')
        actual=leaves(request['tools']);check(len(actual)==6 and set(actual)==allowed,'exact_exposed_tools')
        check(sse[0]['type']=='response.created' and sse[-1]['type']=='response.completed','sse_complete_order')
        check(sum(e['type']=='response.completed' for e in sse)==1 and sum(e['type']=='response.created' for e in sse)==1,'sse_completion_count')
        response=sse[-1]['response'];rid=response['id'];usage=response['usage']
        check(response['model']=='gpt-6-astra' and response['status']=='completed','provider_identity_and_status')
        seq=[e['sequence_number'] for e in sse if 'sequence_number' in e]
        check(seq==list(range(seq[0],seq[0]+len(seq))),'sse_sequence')
        for e in sse:
            check(e.get('model') in (None,'gpt-6-astra'),'event_model')
            if 'response_id' in e: check(e['response_id']==rid,'event_response_id')
            if 'response' in e:
                check(e['response']['id']==rid and e['response'].get('model') in (None,'gpt-6-astra'),'response_consistency')
        outputs=response['output'];added={e['output_index']:e['item'] for e in sse if e['type']=='response.output_item.added'}
        done={e['output_index']:e['item'] for e in sse if e['type']=='response.output_item.done'}
        check(set(done)==set(added)==set(range(len(outputs))),'sse_output_indices')
        for i,item in enumerate(outputs):
            check(done.get(i)==item,'output_done_matches_final')
            check(all(added[i].get(k)==item.get(k) for k in ('id','type','name','namespace','call_id','role')),'output_identity')
            if item['type']=='function_call':
                check((item.get('namespace'),item['name']) in {('mcp__pyrualean','python'),('mcp__pyrualean','finish')},'response_forbidden_call')
                delta=''.join(e['delta'] for e in sse if e['type']=='response.function_call_arguments.delta' and e['output_index']==i)
                argdone=[e['arguments'] for e in sse if e['type']=='response.function_call_arguments.done' and e['output_index']==i]
                check(argdone==[item['arguments']] and delta==item['arguments'],'wire_argument_assembly')
                wire_calls.append((item['name'],strict(item['arguments']),item['call_id'],index))
        check(all(type(usage.get(k)) is int and usage[k]>=0 for k in ('input_tokens','output_tokens','total_tokens')),'usage_integer')
        check(usage['input_tokens']+usage['output_tokens']==usage['total_tokens'],'usage_total')
        cached=usage.get('input_tokens_details',{}).get('cached_tokens');reasoning=usage.get('output_tokens_details',{}).get('reasoning_tokens')
        check(type(cached) is int and 0<=cached<=usage['input_tokens'],'usage_cache')
        check(type(reasoning) is int and 0<=reasoning<=usage['output_tokens'],'usage_reasoning')
        for k in ('input_tokens','output_tokens','total_tokens'): totals[k]+=usage[k]
        totals['cached_input_tokens']+=cached;totals['reasoning_output_tokens']+=reasoning
        check(record['validation']['response_id']==rid and record['validation']['usage']==usage,'guard_summary_matches_raw')
        bf,br,be=bridge[sha(rawreq)]
        check((bf/'request.bin').read_bytes()==rawreq and (bf/'response.bin').read_bytes()==raw,'bridge_guard_exact_body_bytes')
        check(be['outcome']=='completed' and be['capture_complete'] is True and be['worker_exit_code']==0 and be['upstream_status']==200,'bridge_completed')
        check(be['response_sha256']==sha(raw) and be['response_bytes_recorded']==len(raw),'bridge_response_hash')
        check(br['method']=='POST' and br['target']=='/v1/responses','bridge_target')
        gh=[(k.lower(),v) for k,v in record['request_headers_allowlist']]
        bh=[(k.lower(),v) for k,v in br['headers']]
        check(all(x in bh for x in gh) and ('accept-encoding','identity') in bh,'native_end_to_end_headers')
        check(not any(k in ('authorization','cookie','set-cookie','proxy-authorization') for k,_ in bh),'header_archive_allowlist')
        for path in (folder/'request.bin',folder/'response.bin',folder/'record.json'):bind(path,str(path.relative_to(ROOT)))
        for path in bf.iterdir():bind(path,str(path.relative_to(ROOT)))
        http.append(dict(index=index,request_sha256=sha(rawreq),response_sha256=sha(raw),request_bytes=len(rawreq),response_bytes=len(raw),
            model=response['model'],input_tokens=usage['input_tokens'],cached_input_tokens=cached,output_tokens=usage['output_tokens'],
            reasoning_output_tokens=reasoning,total_tokens=usage['total_tokens'],http_status=200,
            response_events=len(sse),release_delay_s=record['release_started_unix']-record['eof_received_unix'],
            byte_identical_through_bridge=True,headers_preserved_with_identity_encoding=True))
    check(len(http)==len(bridge)==3 and len(http)<=contract['max_http_attempts'],'attempt_accounting')
    check([(t,a) for t,a,_,_ in wire_calls]==[(x['tool'],x['arguments']) for x in completed],'wire_to_native_arguments')
    for tool,args,cid,index in wire_calls:
        check(index<len(requests),'tool_feedback_has_next_request')
        rows=[x for x in requests[index]['input'] if x.get('type')=='function_call_output' and x.get('call_id')==cid]
        check(len(rows)==1,'tool_call_id_feedback_binding')
        observed=next(x for x in completed if x['tool']==tool)['result']['content']
        texts=[x['text'] for x in observed if x['type']=='text']
        downstream=[x.get('text') for x in rows[0]['output'] if isinstance(x,dict)]
        check(all(x in downstream for x in texts),'verbatim_native_feedback')
    code=completed[0]['arguments']['code'];cell=(ROOT/'episode/workspace/cell_001.py').read_text()
    check(cell in (code,code+'\n'),'native_saved_cell_matches_wire')
    check(len(list((ROOT/'episode/workspace').glob('cell_*.py')))==1,'python_cell_count')
    prompt=(ROOT/'episode/prompt.txt').read_text();check(sha(prompt.encode())==native['prompt']['sha256'],'native_prompt_hash')
    check(any(x.get('text')==prompt for item in requests[0]['input'] for x in item.get('content',[])),'prompt_in_actual_request')
    check(all(native['generation'][k]==v for k,v in totals.items()),'provider_cost_matches_native')
    turn_usage=[e['usage'] for e in codex if e['type']=='turn.completed']
    check(len(turn_usage)==1 and all(turn_usage[0].get(k)==v for k,v in totals.items() if k!='total_tokens'),'codex_event_cost_matches_provider')
    check(native['generation']['turns']==1 and native['planner_attempts']==1 and not native['generation']['errors'] and not native['generation']['sandbox_flags'],'native_planner_protocol')
    check([x['tool'] for x in ledger]==['view_env_state','move_to','move_to','view_env_state'],'backend_primitive_sequence')
    steps=sum(x.get('env_steps') or 0 for x in ledger);check(steps==sum(x['env_steps'] for x in turns)==native['env_steps']==native['env_steps_total']==9,'step_accounting')
    check(native['calls']==len(ledger)==4 and native['stateful_calls']==sum(x['stateful'] for x in ledger)==2,'primitive_accounting')
    check(all(x['ok'] for x in ledger) and all(x['ok'] and not x['sandbox_flags'] for x in turns),'native_execution_integrity')
    check(native['status']=='completed' and native['environment_success'] is True and native['finish']['environment_terminated'] is True,'backend_terminal')
    stdout=strict(completed[0]['result']['content'][0]['text'])['stdout']
    check('Final: State(step=9,' in stdout and 'success=True, terminated=True, truncated=False' in stdout,'public_final_state_success')
    dist=ledger[2]['summary']['final_dist'];check(dist/5<.005 and ledger[2]['summary']['terminated'] is True,'needlereach_native_distance_predicate')
    capability=read(ROOT/'mcp-capability-observation.json')['requests']
    check(len(capability)==3 and 'resources' not in capability[0]['body']['result']['capabilities'],'mcp_no_resources_capability')
    check(all(x['body']['error']['code']==-32601 for x in capability[1:]),'mcp_resource_methods_unavailable')
    cleanup=read(ROOT/'linux-cleanup.json');owner=read(OWNER/'owner-result.json');execution=read(ROOT/'execution.json')
    initial=read(ROOT/'cgroup-initial.json');service=read(ROOT/'service-finish.json');runner=read(ROOT/'runner-finish.json')
    check(initial['memory.max']=='1610612736' and initial['memory.swap.max']=='0' and initial['pids.max']=='128','cgroup_resource_caps')
    check(cleanup['linux_complete'] and cleanup['unit']['properties']['MainPID']=='0' and not cleanup['observed_pids_alive'] and not cleanup['cgroup']['cgroup.procs'],'linux_reap')
    check(all(x['closed'] for x in cleanup['ports']) and len(cleanup['ports'])==3,'all_owned_listeners_closed')
    check(owner['plan_sha256']==PLAN and owner['windows_cleanup_complete'] and not owner['remaining_owned_workers'] and not owner['windows_fallback_actions'] and not owner['errors'],'windows_reap_no_fallback')
    check(len(owner['owned_workers_observed'])==3,'windows_worker_accounting')
    check(execution['reason'] is None and service['reason'] is None and service['runner_reaped'] and service['runner_exit_code']==0 and runner['native_returned'],'supervision_terminal')
    check(execution['wall_s']<=210 and native['policy_wall_s']<=180,'time_budget')
    samples=read(ROOT/'resource-samples.json');minwin=min(x['windows']['avail_phys_bytes'] for x in samples);minwsl=min(x['wsl_available_bytes'] for x in samples)
    check(minwin>=contract['windows_stop_bytes'] and minwsl>=contract['wsl_stop_bytes'],'memory_stop_thresholds_not_crossed')
    processfiles=list(ROOT.glob('codex-process-*.json'));check(len(processfiles)==1,'one_cli_process')
    process=read(processfiles[0]);check(process['pgid']==process['sid']==process['pid'],'detached_cli_observed')
    argv=process['cmdline'];check(argv[0]==identity['codex_binary']['path'],'exact_codex_binary')
    check('model_providers.pyrualean.request_max_retries=0' in argv and 'model_providers.pyrualean.stream_max_retries=0' in argv,'zero_retry_cli_argv')
    binding=read(ROOT/'config-binding.json');startup_config=identity['config_template'].replace('${GUARD_PORT}',str(binding['guard_port'])).encode()
    final_config=(ROOT/'codex-home/config.toml').read_bytes()
    trust_append=('\n[projects."'+str(ROOT/'episode/workspace')+'"]\ntrust_level = "trusted"\n').encode()
    check(sha(startup_config)==binding['actual_sha256'],'startup_config_template_binding')
    check(final_config==startup_config+trust_append,'only_cli_workspace_trust_append')
    context=[]
    for j,item in enumerate(requests[0]['input']):
        text='\n'.join(x.get('text','') for x in item.get('content',[]) if isinstance(x,dict))
        context.append(dict(index=j,role=item.get('role'),text_sha256=sha(text.encode()),chars=len(text),is_native_prompt=text==prompt))
    check(len(context)==3 and [x['is_native_prompt'] for x in context]==[False,False,True],'initial_context_shape')
    current_linux=[]
    for pid,old in [(str(process['pid']),process),*[(pid,info) for s in samples for pid,info in s['processes'].items()]]:
        try:
            if Path('/proc',pid,'stat').read_text().split()[21]==old['stat'].split()[21]:current_linux.append(pid)
        except OSError:pass
    check(not current_linux,'current_observed_linux_identities_gone')
    current_windows=read(REPO/'_internal/native_codex_live_audit/windows-current.json')
    check(current_windows['plan_sha256']==PLAN and current_windows['owner_result_sha256']==sha((OWNER/'owner-result.json').read_bytes())
          and not current_windows['still_alive_matching_identities'] and not current_windows['unique_path_worker_pids'],'current_windows_identities_gone')
    for path in [*ROOT.glob('*.json'),*ROOT.glob('*.jsonl'),*ROOT.glob('*.log'),*list((ROOT/'episode').glob('*')),*list((ROOT/'episode/workspace').glob('*.py'))]:
        if path.is_file():bind(path,str(path.relative_to(ROOT)))
    for name in ('owner.json','owner-result.json','windows-heartbeat.jsonl','supervisor.log'):bind(OWNER/name,'windows-owner/'+name)
    bind(ROOT/'codex-home/config.toml','codex-home/config.toml')
    bind(REPO/'_internal/native_codex_live_audit/windows-current.json','audit/windows-current.json')
    observer=read(ROOT/'observer-error.json') if (ROOT/'observer-error.json').exists() else None
    warnings=[]
    if observer: warnings.append({'kind':'observer_error_preserved','error_type':observer.get('error_type'),'interpretation':'Only exception type was recorded, without path/errno. A disappearing /proc entry is a plausible inference, not an established cause. Independently, complete Codex identity and all three MCP capability replies exist; no runtime repair or retry occurred.'})
    if cleanup['stop']['exit_code']!=0: warnings.append({'kind':'post_exit_systemd_stop','exit_code':cleanup['stop']['exit_code'],'interpretation':'Transient unit already not-found; MainPID zero, cgroup absent, observed identities gone, and all owned ports closed.'})
    warnings.append({'kind':'cli_config_append','interpretation':'Codex appended only a trusted-workspace project section. Startup and final configuration hashes intentionally differ; all pre-existing bytes are identical.'})
    return dict(schema='native-surrol-codex-live-independent-audit-v1',passed=not failures,checks=checks,failures=failures,warnings=warnings,
        plan_sha256=PLAN,source_and_asset_files_checked=source_count,private_raw_root=str(ROOT),private_owner_root=str(OWNER),
        task='NeedleReach',seed=0,native_status=native['status'],environment_success=native['environment_success'],env_steps=steps,
        http_attempts=len(http),provider_completions=len(http),provider_declared_model='gpt-6-astra',requested_reasoning_effort='high',
        codex_outer_turns=1,python_cells=1,mcp_finish_calls=1,backend_primitive_calls=len(ledger),backend_stateful_calls=2,
        usage=totals,requests=http,environment_terminal_distance_world_units=dist,environment_terminal_distance_metres=dist/5,
        timing={'policy_s':native['policy_wall_s'],'native_total_s':native['total_wall_s'],'linux_outer_s':execution['wall_s'],'windows_owner_s':owner['wall_s']},
        configuration={'startup_sha256':sha(startup_config),'final_sha256':sha(final_config),'only_added_workspace_trust':True},
        first_request_context=context,
        cleanup={'linux':True,'windows':True,'fallback_actions':0,'three_listeners_closed':True,'observed_windows_workers':len(owner['owned_workers_observed'])},
        resources={'sampled_cgroup_peak_bytes':execution['sampled_memory_peak_bytes'],'windows_min_available_bytes':minwin,'wsl_min_available_bytes':minwsl},
        evidence_sha256=evidence,limits=['One restricted-builtin mechanism smoke, not a benchmark or paper-exact tool environment.',
        'Provider model fields are declarations, not proof of the internal model engine.',
        'Cost is actual reported token usage; no dollar pricing is inferred. Reasoning tokens were reported as zero despite high requested effort.',
        'Full SSE buffering changes execution timing; complete HTTP EOF preceded original-byte release.',
        'Fresh Codex adds its built-in instructions, installed system-skill/permission summary, and environment context alongside the unchanged native prompt; this is not native-prompt-only input.',
        'No credential/config contents were read by this audit. This is not an independent secret-scan guarantee for private bridge raw bodies.',
        'Backend predicate is corroborated from native result/public state and action ledger, not recomputed through another simulator run.'])

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    report=audit();a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False);f.write('\n')
    print(json.dumps({k:report[k] for k in ('passed','checks','failures','warnings','http_attempts','environment_success','env_steps','usage')}))
    return 0 if report['passed'] else 2
if __name__=='__main__':raise SystemExit(main())
