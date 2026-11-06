"""Complementary stdlib-only raw cross-check of an already complete archive.

Never imports repository execution/audit modules; never calls a model, simulator,
network, subprocess, or git. All artifact paths must remain in --archive-root.
The strict archived reporter remains responsible for the full native transcript,
access checker, sampler provenance, and watchdog audit. This second implementation
reconstructs raw costs, case/cache mappings, parent/gate chains and final verdicts.
"""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath

TASKS=('BiPegTransfer','NeedleRegrasp','PegTransfer')
METHODS=('B2','B3','B4','C1','A1')
KEYS=('task','seed','case_id','policy_sha256','environment_identity','observation_identity','initial_identity')
TOKENS=('input_tokens','cached_input_tokens','output_tokens','reasoning_output_tokens','total_tokens')

def need(ok, label):
    if not ok: raise ValueError(label)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def digest(value): return sha(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())
def strict(raw):
    def pairs(items):
        obj={}
        for k,v in items:
            need(k not in obj,'duplicate JSON key');obj[k]=v
        return obj
    def constant(_): raise ValueError('nonfinite JSON constant')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=constant)
def slot_plan():
    out=[]
    for rnd in range(2):
        for ti,task in enumerate(TASKS):
            shift=(ti+rnd)%5
            for method in METHODS[shift:]+METHODS[:shift]:
                out.append(dict(slot_id=f'{task}_{method}_r{rnd}',index=len(out),task=task,method=method,round_index=rnd))
    return out
def tokens(payload):
    u=payload.get('usage');need(type(u) is dict,'missing actual provider usage')
    out={target:u.get(source) for target,source in (('input_tokens','prompt_tokens'),('output_tokens','completion_tokens'),('total_tokens','total_tokens'))}
    need(all(type(v) is int and v>=0 for v in out.values()),'invalid provider token integer')
    need(out['total_tokens']==out['input_tokens']+out['output_tokens'],'provider token sum')
    for target,section,field,cap in (('cached_input_tokens','prompt_tokens_details','cached_tokens','input_tokens'),('reasoning_output_tokens','completion_tokens_details','reasoning_tokens','output_tokens')):
        detail=u.get(section);need(detail is None or type(detail) is dict,'invalid provider detail')
        v=detail.get(field) if detail is not None else None
        need(v is None or type(v) is int and 0<=v<=out[cap],'invalid provider detail count');out[target]=v
    return out

class Check:
    def __init__(self,archive,suite,report,expected):
        self.archive=Path(archive).resolve();self.hashes={};self.physical={};self.logical={};self.policies={};self.ancestry={}
        self.suite=self.inside(self.archive/suite);self.report_path=Path(report).resolve();self.expected=expected
    def inside(self,path):
        path=Path(path).resolve()
        need(path==self.archive or self.archive in path.parents,'artifact escapes immutable archive')
        return path
    def external(self,ref):
        need(not Path(ref).is_absolute() and not PureWindowsPath(ref).is_absolute(),'external ref must be archive-relative; no live-tree fallback')
        return self.inside(self.archive/ref)
    def raw(self,path):
        path=self.inside(path);raw=path.read_bytes();self.hashes[path.relative_to(self.archive).as_posix()]=sha(raw);return raw
    def read(self,path):return strict(self.raw(path))
    def rows(self,path):return [strict(x) for x in self.raw(path).splitlines() if x.strip()]
    def bundle_source(self,task):return self.bundle['policies'][task]
    def lineage(self,candidate,ancestors):
        task=candidate['task'];p0=digest(self.bundle_source(task));parent=candidate['parent_policy_sha256'];seen={candidate['candidate_sha256']}
        for row in ancestors:
            h=row['candidate_sha256'];need(h==parent and h not in seen,'missing/cyclic/reordered ancestry')
            need(h==digest({k:v for k,v in row.items() if k!='candidate_sha256'}),'ancestor content hash')
            need(row['task']==task and row['source_bundle_sha256']==self.bundle['bundle_sha256'],'ancestor source/task')
            seen.add(h);parent=row['parent_policy_sha256']
        need(parent==p0,'lineage does not reach unchanged full P0 object')
    def episode(self,case,policy,origin,logical_id):
        key={k:case[k] for k in KEYS};key['policy_sha256']=policy;h=digest(key)
        if h in self.physical:return self.physical[h]
        rec=self.read(self.suite/f'physical/{h}.json')
        need(rec['cache_key']==key and rec['cache_key_sha256']==h,'full cache identity')
        source=self.bundle_source(case['task']);bootstrap=policy==digest(source)
        if bootstrap:
            folder=self.external(case['artifact_ref']);execution=self.read(folder/'execution.json')
            need(rec['physical_ref']==case['artifact_ref'] and rec['origin_slot_index']==-1 and rec['owner_logical_slot']=='external_bootstrap','original bootstrap cache owner')
            responses=source['responses']
        else:
            folder=self.suite/f'operations/evaluation/{h}/artifact';execution=self.read(folder.parent/'execution.json')
            need(rec['origin_slot_index']==origin and rec['owner_logical_slot']==logical_id,'new physical first-owner/origin')
            need(rec['physical_ref'].replace('\\','/').endswith('/operations/evaluation/'+h+'/artifact'),'candidate physical reference')
            candidate=self.read(folder/'candidate.json');lineage=self.read(folder/'lineage.json');ancestors=lineage['ancestors']
            need(candidate==self.policies[policy] and ancestors==self.ancestry[policy],'execution policy/ancestry')
            self.lineage(candidate,ancestors);responses=self.read(folder/'candidate_responses.json')
            need(responses==self.responses(candidate),'candidate sequence changed')
            impl=self.read(folder/'implementation.json');need(impl==self.implementation,'episode frozen implementation')
            validation=self.read(folder/'validation.json')
            need(validation['candidate_checks_passed'] is True and validation['compile_passed'] is True and validation['native_audit_flags']==[],'candidate static receipt')
        need(execution['timed_out'] is False and execution['exit_code']==0,'physical timeout/infrastructure failure')
        audit=rec['audit'];need(audit['valid'] is True and not audit['policy_violation'] and not audit['access_violation'],'strict reporter access/evidence finding')
        need(digest(audit['evidence_sha256'])==audit['artifact_sha256']==rec['physical_sha256'],'physical evidence map identity')
        for name,expected in audit['evidence_sha256'].items():need(sha(self.raw(folder/name))==expected,'physical raw evidence changed: '+name)
        result=self.read(folder/'result.json');initial=self.read(folder/'initial.json')
        need((result['task'],result['seed'])==(case['task'],case['seed']),'physical task/seed')
        need(result['status'] in ('completed','timeout','malformed') and result['error'] is None and type(result['environment_success']) is bool,'physical native terminal')
        need(result['max_episode_steps']==50 and result['offline_budget_s']==120,'physical horizon/budget')
        need(all(result[k]==0 for k in ('evaluation_model_calls','evaluation_tokens','network_requests')),'evaluation API use')
        measured={}
        for name,field in [('scene','initial_scene_sha256'),('observation','initial_observation_sha256'),('trajectory','trajectory_sha256')]:
            data=self.read(folder/f'host_diagnostics/{name}.json');measured[field]=None if data is None else digest(data)
            if name=='scene':need((data['task'],data['seed'])==(case['task'],case['seed']),'raw initial scene identity')
        card=self.read(folder/'card.json');images=[]
        for name,path in card['images'].items():images.append(dict(name=name,sha256=sha(self.raw(folder/'card'/Path(path.replace('\\','/')).name))))
        measured['initial_images']=sorted(images,key=lambda x:x['name'])
        need(measured==case['initial'] and digest(measured)==case['initial_identity'],'raw initial state differs across method/case')
        need(all(result[k]==initial[k]==v for k,v in measured.items()),'result/pre-execution initial fingerprint')
        ledger=self.rows(folder/'calls.jsonl');turns=self.read(folder/'tool_turns.json')
        need(all(type(c.get('env_steps') or 0) is int and (c.get('env_steps') or 0)>=0 for c in ledger),'ledger steps')
        steps=sum(c.get('env_steps') or 0 for c in ledger)
        need(steps==sum(t['env_steps'] for t in turns)==result['env_steps'] and 0<=steps<=50,'raw ledger/turn/result steps')
        need(not any(t.get('sandbox_flags') for t in turns),'native runtime flags')
        generation=self.read(folder/'native_replay/generation.json');messages=self.read(folder/'native_replay/messages.json');dispatch=self.rows(folder/'dispatch.jsonl')
        assistants=[m for m in messages if m.get('role')=='assistant'];consumed=result['recorded_responses_consumed']
        need(generation==result['native_dispatch'] and generation['requests']==consumed==len(dispatch)==len(assistants),'in-memory dispatch counts')
        need(assistants==responses[:consumed] and result['response_sequence_sha256']==digest(responses),'actual dispatched policy bytes')
        need(generation['model']=='IN_MEMORY_RECORDED_RESPONSES' and all(generation[k]==0 for k in TOKENS),'replay model/zero token accounting')
        need([d['index'] for d in dispatch]==list(range(1,consumed+1)),'dispatch order')
        need(all(d['source_response_sha256']==digest(r) and d['usage']=={'prompt_tokens':0,'completion_tokens':0,'total_tokens':0} for d,r in zip(dispatch,responses)),'dispatch hash/zero usage')
        need(result['environment_success'] is audit['environment_success'] and steps==audit['env_steps'],'raw verdict differs from serialized audit')
        row=dict(case_id=case['case_id'],task=case['task'],seed=case['seed'],initial_identity=case['initial_identity'],policy_sha256=policy,
                 success=result['environment_success'],status=result['status'],env_steps=steps,cache_key_sha256=h,physical_sha256=rec['physical_sha256'],
                 origin=rec['origin_slot_index'],owner=rec['owner_logical_slot'],wall_s=result['wall_s'],process_wall_s=execution['wall_s'],dispatches=consumed)
        self.physical[h]=row;return row
    @staticmethod
    def responses(candidate):
        calls=[('python',{'code':c['code']}) for c in candidate['cells']]+[('finish',candidate['finish'])]
        return [{'role':'assistant','content':None,'tool_calls':[{'id':f"repair_{candidate['candidate_sha256'][:16]}_{i:02d}",'type':'function',
                 'function':{'name':tool,'arguments':json.dumps(args,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)}}]} for i,(tool,args) in enumerate(calls,1)]
    def logical_row(self,lid,case=None,policy=None,origin=-1,reason=None):
        need(lid not in self.logical,'logical slot repeated')
        rec=self.read(self.suite/'logical'/(lid+'.json'))
        need(rec['logical_id']==lid and rec['manifest_sha256']==self.expected,'logical manifest identity')
        if reason is not None:
            need(rec['state']=='not_dispatched' and rec['reason']==reason,'undispatched reason')
            need(all(rec[k] is None for k in ('reused','physical_ref','physical_sha256','cache_key_sha256','environment_success')),'undispatched slot invented result')
            self.logical[lid]=None;return None
        row=self.episode(case,policy,origin,lid)
        need(rec['state']=='audited' and rec['environment_success'] is row['success'],'logical backend verdict')
        need(rec['cache_key_sha256']==row['cache_key_sha256'] and rec['physical_sha256']==row['physical_sha256'],'logical physical binding')
        need(type(rec['reused']) is bool and rec['reused']==(row['owner']!=lid),'reuse ownership')
        result={**row,'logical_id':lid,'reused':rec['reused']};self.logical[lid]=result;return result
    def generation(self,slot,parent):
        sid=slot['slot_id'];folder=self.suite/f'operations/generation/{sid}/artifact'
        record=self.read(folder/'result.json');execution=self.read(folder.parent/'execution.json');context=self.read(self.suite/f'slots/{sid}/context.json')
        need(context=={'task':slot['task'],'source_bundle_sha256':self.bundle['bundle_sha256'],'parent_policy_sha256':parent},'generation parent context')
        need(not execution['timed_out'] and execution['exit_code'] in (0,2),'unknown generation process')
        raw=self.raw(folder/'request.body.json');request=strict(raw)
        need(raw==self.raw(self.suite/f'slots/{sid}/request.body.json') and sha(raw)==record['request_sha256'],'generation exact request bytes')
        need(len(raw)<=128000 and request['model']=='gpt-6-astra' and request['reasoning_effort']=='high' and request['max_tokens']==8192,'generation request constraints')
        need(record['context']==context and record['automatic_retries']==0 and record['http_attempts']==1,'single generation attempt')
        parsed=None;usage=None;bodyhash=None
        if record['status']=='transport_error':
            need(not (folder/'response.body').exists() and record['tokens'] is None,'transport unknown cost')
        else:
            rawbody=self.raw(folder/'response.body');meta=self.read(folder/'response.metadata.json');bodyhash=sha(rawbody)
            need(record['response_sha256']==meta['body_sha256']==bodyhash and record['response_bytes']==len(rawbody),'response bytes receipt')
            need(record['http_status']==meta['status'] and record['response_body_complete'] is True,'response HTTP receipt')
            try:parsed=strict(rawbody)
            except (ValueError,UnicodeError):need(meta['status']!=200,'invalid JSON on successful provider receipt')
            if parsed is not None:
                try:usage=tokens(parsed)
                except ValueError:need(meta['status']!=200,'missing/invalid successful provider cost')
            if meta['status']==200:need(parsed['model']=='gpt-6-astra','wrong provider-declared model')
        need(record['tokens']==usage,'normalized cost differs from raw provider usage')
        if record['status']=='valid_candidate':
            calls=parsed['choices'][0]['message']['tool_calls'];need(len(calls)==1 and calls[0]['function']['name']=='submit_candidate','candidate submission call')
            args=strict(calls[0]['function']['arguments']);need(set(args)=={'diagnosis','cells','finish'},'candidate submission fields')
            candidate={'schema':'pyrua-surrol-repair-policy-v1',**context,'cells':args['cells'],'finish':args['finish']};candidate['candidate_sha256']=digest(candidate)
            need(candidate==self.read(folder/'candidate.json'),'candidate is not exact raw submission')
        else:candidate=None
        return dict(slot_id=sid,status=record['status'],model=None if parsed is None else parsed.get('model'),tokens=usage,
                    http_attempts=1,response_sha256=bodyhash,candidate=candidate,wall_s=record['wall_s'])
    def run(self):
        manifest=self.read(self.suite/'manifest.json');identity=manifest['identity'];config=identity['config']
        need(manifest['identity_sha256']==digest(identity)==self.expected,'explicit expected manifest mismatch')
        need(config['fake'] is False and identity['slots']==slot_plan(),'real fixed schedule')
        need(config['planned_rollout_slots']==1260 and config['planned_final_slots']==720 and config['planned_generation_slots']==30,'fixed plan denominator')
        need(not (self.suite/'stop.json').exists(),'campaign stopped')
        self.bundle=self.read(self.suite/'source_bundle.json');self.implementation=self.read(self.suite/'implementation.json')
        need(self.bundle['bundle_sha256']==digest({k:v for k,v in self.bundle.items() if k!='bundle_sha256'})==identity['bundle_sha256'],'full source bundle identity')
        need(sha(self.raw(self.suite/'source_bundle.json'))==identity['bundle_file_sha256'],'source bundle raw bytes')
        need(self.implementation==identity['implementation'],'implementation frozen')
        report_raw=self.report_path.read_bytes();report=strict(report_raw)
        need(report['complete_valid'] is True and report['fake'] is False and report['manifest_sha256']==self.expected and not report['errors'],'strict complete independent report required')
        need(sha(self.raw(self.archive/'scripts/report_repair_suite.py'))==report['reporter_source_sha256'],'archived reporter source')
        need(sha(self.raw(self.archive/'repro/repair/audit.py'))==report['evidence_auditor_source_sha256']==self.implementation['repair_sources']['files']['repro/repair/audit.py'],'archived raw auditor source')
        for name,h in report['artifact_hashes'].items():need(sha(self.raw(self.suite/name))==h,'strict report raw binding')
        self.cases={c['case_id']:c for c in identity['bootstrap']}
        need(len(self.cases)==120 and {(c['task'],c['seed']) for c in self.cases.values()}=={(t,s) for t in TASKS for s in range(40)},'fixed 120 bootstrap cases')
        for c in self.cases.values():
            need(c['rank']==c['seed'] and c['initial_identity']==digest(c['initial']) and c['policy_sha256']==digest(self.bundle_source(c['task'])),'frozen case identity')
            need(c['environment_identity']==digest(self.implementation['frozen_dependencies']),'frozen environment identity')
            source=self.bundle_source(c['task']);need(c['observation_identity']==digest({k:source['execution'][k] for k in ('feedback','images','tool_choice','nudges')}),'frozen observation identity')
            self.logical_row('bootstrap/'+c['case_id'],c,c['policy_sha256'])
        incumbent={(t,m):digest(self.bundle_source(t)) for t in TASKS for m in METHODS};generated=[];gates=[]
        for slot in slot_plan():
            sid=slot['slot_id'];task=slot['task'];method=slot['method'];before=incumbent[task,method];p0=digest(self.bundle_source(task));parent=p0 if method=='B2' else before
            terminal=self.read(self.suite/f'slots/{sid}/terminal.json')
            need(all(terminal[k]==v for k,v in slot.items()) and terminal['manifest_sha256']==self.expected,'terminal exact slot identity')
            need(terminal['incumbent_before']==before and terminal['generation_parent_sha256']==parent,'incumbent/generator parent separation')
            selected=self.read(self.suite/f'slots/{sid}/selection.json');ids=selected['selected_case_ids'];regression=selected['regression_case_ids']
            need(len(ids)==len(set(ids))==7 and ids==sorted(ids,key=lambda c:self.cases[c]['rank']),'seven unique sorted selected cases')
            need(all(self.cases[c]['task']==task for c in ids),'selected task')
            need(regression==[c['case_id'] for c in sorted(self.cases.values(),key=lambda c:c['rank']) if c['task']==task and c['seed']<4] and set(regression)<=set(ids),'fixed regression four')
            parents=[self.logical_row(f'search/{sid}/parent_{i}',self.cases[c],before,slot['index']) for i,c in enumerate(ids)]
            gen=self.generation(slot,parent);generated.append(gen);need(terminal['generation_status']==gen['status'],'terminal raw generation status')
            candidate=gen['candidate']
            if candidate is None:
                need(terminal['status']=='generation_rejected' and terminal['incumbent_after']==before,'rejected generation changed incumbent')
                for i in range(7):self.logical_row(f'search/{sid}/candidate_{i}',reason=gen['status']+'_not_dispatched')
                continue
            h=candidate['candidate_sha256'];ancestors=[] if parent==p0 else [self.policies[parent]]+self.ancestry[parent]
            need(self.read(self.suite/f'policies/{h}.json')==candidate and self.read(self.suite/f'ancestors/{h}.json')==ancestors,'saved candidate lineage')
            self.lineage(candidate,ancestors);self.policies[h]=candidate;self.ancestry[h]=ancestors
            candidates=[self.logical_row(f'search/{sid}/candidate_{i}',self.cases[c],h,slot['index']) for i,c in enumerate(ids)]
            repairs=[p['case_id'] for p,c in zip(parents,candidates) if not p['success'] and c['success']]
            regressions=[p['case_id'] for p,c in zip(parents,candidates) if p['success'] and not c['success']]
            gain=sum(c['success'] for c in candidates)>sum(p['success'] for p in parents)
            reasons=[]
            if set(regressions)&set(regression):reasons.append('regression_in_R')
            if not gain:reasons.append('no_strict_success_gain')
            if not repairs:reasons.append('no_failure_to_success')
            expected_gate=dict(valid=True,accepted=not reasons,reasons=reasons,parent_successes=sum(p['success'] for p in parents),candidate_successes=sum(c['success'] for c in candidates),repairs=repairs,regressions=regressions)
            need(self.read(self.suite/f'slots/{sid}/gate.json')==expected_gate,'gate not derived from seven raw paired outcomes')
            after=h if not reasons else before
            need(terminal['incumbent_after']==after and terminal['candidate_sha256']==h and terminal['status']==('accepted' if not reasons else 'candidate_rejected'),'acceptance chain')
            incumbent[task,method]=after;gates.append(dict(slot_id=sid,generator_parent=parent,incumbent_before=before,incumbent_after=after,**expected_gate))
        finalists={t:{'B0':digest(self.bundle_source(t)),**{m:incumbent[t,m] for m in METHODS}} for t in TASKS}
        need(self.read(self.suite/'finalists.json')==finalists,'finalists not accepted-incumbent chain')
        final=[];tables={m:{} for m in ('B0',)+METHODS}
        for t in TASKS:
            cases=sorted((c for c in self.cases.values() if c['task']==t),key=lambda c:c['seed'])
            for m in ('B0',)+METHODS:
                rows=[self.logical_row(f'final/{t}/{m}/{c["case_id"]}',c,finalists[t][m],30) for c in cases]
                for row in rows:final.append(dict(method=m,**row))
                score=sum(r['success'] for r in rows);tables[m][t]=score
                need(report['methods'][m]['tasks'][t]['verified']==40 and report['methods'][m]['tasks'][t]['successes']==score,'reported final40 differs from raw')
        actual={p.relative_to(self.suite/'logical').as_posix()[:-5] for p in (self.suite/'logical').rglob('*.json')}
        need(len(self.logical)==1260 and set(self.logical)==actual and len(final)==720,'exact 1260/720 complete logical files')
        need({p.stem for p in (self.suite/'physical').glob('*.json')}==set(self.physical),'orphan/unverified physical record')
        need({p.stem for p in (self.suite/'policies').glob('*.json')}==set(self.policies)
             and {p.stem for p in (self.suite/'ancestors').glob('*.json')}==set(self.policies),'orphan candidate/ancestry file')
        need({p.name for p in (self.suite/'operations/generation').iterdir() if p.is_dir()}=={s['slot_id'] for s in slot_plan()},'exact 30 physical generation attempts')
        need({p.name for p in (self.suite/'operations/evaluation').iterdir() if p.is_dir()}=={h for h,r in self.physical.items() if r['origin']>=0},'orphan/new evaluation operation')
        unique_steps=sum(p['env_steps'] for p in self.physical.values());unique_wall=sum(p['wall_s'] for p in self.physical.values())
        need(report['evaluation_cost']['unique_verified_physical_episodes']==len(self.physical) and report['evaluation_cost']['environment_steps_unique_verified']==unique_steps,'unique physical cost differs')
        need(abs(report['evaluation_cost']['episode_wall_s_unique_verified']-unique_wall)<1e-6,'unique episode wall cost differs')
        need(abs(report['evaluation_cost']['process_wall_s_unique_verified']-sum(p['process_wall_s'] for p in self.physical.values()))<1e-6,'unique process wall cost differs')
        need(report['evaluation_cost']['recorded_dispatches_unique_verified']==sum(p['dispatches'] for p in self.physical.values()),'dispatches are counted once per physical episode')
        reused=sum(r is not None and r['reused'] for r in self.logical.values());need(reused==report['verified_reused_logical_slots'],'reused logical total')
        known={k:sum(g['tokens'][k] for g in generated if g['tokens'] is not None and g['tokens'][k] is not None) for k in TOKENS}
        coverage={k:sum(g['tokens'] is not None and g['tokens'][k] is not None for g in generated) for k in TOKENS}
        totals={k:known[k] if coverage[k]==30 else None for k in TOKENS}
        need(report['generation_cost']['known_token_totals']==known and report['generation_cost']['tokens']==totals,'all30 provider cost totals')
        need(report['generation_cost']['physical_attempt_records']==30 and report['generation_cost']['http_attempts_known_lower_bound']==30,'all30 HTTP attempt accounting')
        need(report['source_development_cost_once']==self.bundle['source_development_cost'],'source development cost counted once')
        confirmation=identity['confirmation'];extra_steps=0
        need(confirmation['not_in_original_bank_denominator'] is True and len(confirmation['cases'])==3,'confirmation separate cohort')
        for c in confirmation['cases']:
            folder=self.external(c['artifact_ref']);r=self.read(folder/'result.json');e=self.read(folder/'execution.json')
            need(not r['environment_success'] and not e['timed_out'] and e['exit_code']==0,'confirmation raw terminal')
            need(all(r[k]==0 for k in ('evaluation_model_calls','evaluation_tokens','network_requests')),'confirmation API cost')
            extra_steps+=r['env_steps']
        need(extra_steps==confirmation['additional_environment_steps']==report['confirmation_extra_cost']['environment_steps'],'confirmation cost separate')
        for g in generated:g.pop('candidate')
        return dict(schema='repair-v3-complementary-archive-check-v1',passed=True,archive_only=True,manifest_sha256=self.expected,
            strict_report_sha256=sha(report_raw),development_only=True,finalists=finalists,final_scores_out_of_40=tables,final_rows=final,
            lineage_gate_rows=gates,generation_rows=generated,provider_token_totals=totals,provider_known_lower_bounds=known,provider_token_coverage=coverage,
            logical_slots=1260,final_logical_slots=720,reused_logical_slots=reused,unique_physical_episodes=len(self.physical),
            unique_environment_steps=unique_steps,unique_episode_wall_s=unique_wall,source_cost_once_sha256=digest(self.bundle['source_development_cost']),
            confirmation_additional_episodes=3,confirmation_additional_steps=extra_steps,evidence_sha256=dict(sorted(self.hashes.items())),
            limitations=['Complements the strict archive reporter; does not replace its complete native transcript, access/sandbox and watchdog validation.',
                'Does not rerun the sampler/prompt builder or assert independent packet capture/actual provider model-engine identity.',
                'All final scenes are reused development cases. No held-out or cross-task generalization claim.',
                'This helper expects all 30 generation slots dispatched. A declared preflight block requires explicit review; it is never silently converted to a zero-cost success.'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive-root',type=Path,required=True);p.add_argument('--suite-relative',required=True)
    p.add_argument('--complete-report',type=Path,required=True);p.add_argument('--expected-manifest-sha256',required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();archive=a.archive_root.resolve();out=a.out.resolve()
    need(not (out==archive or archive in out.parents),'output must be outside immutable archive')
    need(not Path(a.suite_relative).is_absolute() and not PureWindowsPath(a.suite_relative).is_absolute(),'suite path must be archive-relative')
    report=Check(archive,a.suite_relative,a.complete_report,a.expected_manifest_sha256).run()
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:report[k] for k in ('passed','manifest_sha256','logical_slots','final_logical_slots','unique_physical_episodes','provider_token_totals')}))
if __name__=='__main__':main()
