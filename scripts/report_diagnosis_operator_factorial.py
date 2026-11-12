"""Reconstruct requests, active decisions, operator ancestry and held-out execution.

Read-only final audit. No inference requests or new simulator executions occur.
All posterior statements remain conditional on the supplied prediction model.
"""
import argparse
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha,digest,verify_seal,validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.program_learning.active import ActiveDiagnosis
from repro.repair.generation import _strict_json,_usage
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_factorial.learning import fitness,choose
from repro.operator_learning.edits import apply_operator
from repro.operator_learning.proposal import validate_population
from repro.diagnosis_operator.learning import BRANCHES,schedule,shortlist,predicted_choice,pair_value
from repro.diagnosis_operator.proposal import EVOLVE_SYSTEM,PREDICT_SYSTEM,prediction_tool,validate_predictions
from scripts.run_diagnosis_operator_factorial import implementation,evidence_view,predict_view,EVOLVE_TOOL,pair_check


def need(condition,message):
    if not condition:raise ValueError(message)


class Audit:
    def __init__(self,out,search_only=False):
        self.search_only=search_only
        self.out=out;self.m=m=verify_seal(read(out/'manifest.json'))
        need(m['implementation']==implementation(),'implementation drift')
        for p,h in m['inputs'].items():need(sha(out/p)==h,'frozen input drift')
        for key in ('shared_operator_audit','shared_operator_proposal'):
            ref=m[key];need(sha(ROOT/ref['path'])==ref['sha256'],'shared provenance drift')
        for path,ref in m['historical_failure_refs'].items():
            need(sha(ROOT/path/'result.json')==ref['result'] and sha(ROOT/path/'native_runtime/messages.json')==ref['messages'],'historical feedback drift')
        need(m['branches']==list(BRANCHES) and m['schedule']=={b:schedule(b) for b in BRANCHES},'acquisition schedule drift')
        self.budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
        need(search_only or not self.budget['unsettled'],'final ledger has pending attempts')
        self.claims={r['claim']['sha256']:r for r in self.budget['attempts']}
        need(len(self.claims)==len(self.budget['attempts']),'duplicate claim')
        self.seen=set();self.episodes=[];self.models=[];self.applications={};self.app_cache={};self.programs=set()
        self.expected_jobs=set();self.expected_proposals=set();self.decisions=set();self.pairs=set();self.posteriors=set()
        self.matrices=set();self.ancestries=0;self.branch_pair_counts={}

    def claim(self,claim,kind,proposal):
        verify_seal(claim);h=claim['sha256']
        need(h in self.claims and self.claims[h]['claim']==claim and h not in self.seen,'unrecorded or reused claim')
        need(claim['kind']==kind and claim['proposal_sha256']==proposal,'claim inputs differ')
        self.seen.add(h);return self.claims[h]['receipt']

    def proposal(self,label,system,tool,view,validator):
        base=self.out/'search'/label;pd=base/'proposal';self.expected_proposals.add(pd)
        need(read(base/'view.json')==view,'branch feedback isolation differs: '+label)
        raw=request_bytes([{'role':'system','content':system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],tool)
        need(raw==(pd/'request.body.json').read_bytes() and len(raw)<=128000,'model request reconstruction differs')
        r=read(pd/'result.json');receipt=self.claim(read(pd/'claim.json'),'model_call',sha(pd/'request.body.json'))
        need(r['request_sha256']==sha(pd/'request.body.json') and r['tool_sha256']==digest(tool),'request/tool hash differs')
        need(r['generator_sha256']==sha(ROOT/'repro/program_learning/proposals.py'),'proposal implementation differs')
        need(receipt['evidence_sha256']==sha(pd/'result.json'),'model settlement differs')
        payload=None;tokens=None
        if (pd/'response.body').exists():
            need(sha(pd/'response.body')==r['response_sha256'],'model response drift')
            try:payload=_strict_json((pd/'response.body').read_text(encoding='utf-8'));tokens=_usage(payload)
            except (ValueError,TypeError):pass
        need(tokens==r['tokens'] and r['automatic_retries']==0 and r['http_attempts']==1,'usage/retry accounting differs')
        need(receipt['costs']=={'tokens':tokens['total_tokens'] if tokens else None,'wall_s':r['wall_s'],'http_attempts':r['http_attempts']},'model cost differs')
        status='completed' if r['status']=='valid_proposal' else r['status']
        need(receipt['status']==status,'model disposition differs')
        value=None;ref=None
        if r['status']=='valid_proposal':
            need(r['http_status']==200 and payload['model']=='gpt-6-astra' and tokens is not None,'accepted model routing/status differs')
            need(payload.get('usage')==r['provider_usage'] and payload['model']==r['response_model'],'provider metadata differs')
            need(len(payload['choices'])==1 and payload['choices'][0]['finish_reason']=='tool_calls','ambiguous completion')
            message=payload['choices'][0]['message'];calls=message['tool_calls']
            need(message['role']=='assistant' and len(calls)==1 and calls[0]['type']=='function','invalid function completion')
            need(calls[0]['function']['name']==tool['function']['name'],'wrong proposal tool')
            value=validator(_strict_json(calls[0]['function']['arguments']))
            need(value==read(pd/'submission.json') and r['submission_sha256']==sha(pd/'submission.json'),'validated submission differs')
            ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
        else:
            need(not (pd/'submission.json').exists(),'rejected proposal retained as valid')
            if r['status']=='invalid_proposal':
                rejected=False
                try:
                    choices=payload['choices'];need(len(choices)==1 and choices[0]['finish_reason']=='tool_calls','completion')
                    calls=choices[0]['message']['tool_calls'];need(len(calls)==1 and calls[0]['function']['name']==tool['function']['name'],'tool')
                    validator(_strict_json(calls[0]['function']['arguments']))
                except Exception:rejected=True
                need(rejected,'recorded rejection cannot be reproduced')
        self.models.append({'path':pd.relative_to(self.out).as_posix(),'status':r['status'],'tokens':tokens,'wall_s':r['wall_s']})
        return value,ref

    def application(self,label,p,operator,ref):
        path=self.out/'applications'/label/f'{p}.json';parent=read(self.out/'parents'/f'{p}.json')
        cache=digest({'parent':parent,'operator':operator,'ref':ref})
        if cache not in self.app_cache:
            try:app={'status':'original','program':parent,'edits':[]} if operator is None else apply_operator(parent,operator,ref)
            except Exception as exc:app={'status':'invalid_application','error_type':type(exc).__name__}
            self.app_cache[cache]=app
        app=self.app_cache[cache]
        need(read(path)==app,'operator application differs: '+path.relative_to(self.out).as_posix())
        self.applications[path]=app;return app

    def episode(self,c,label,program):
        dest=self.out/label/c['id'];jp=dest.parent/(dest.name+'-job.json');self.expected_jobs.add(jp)
        job=read(jp);case={'id':dest.relative_to(self.out).as_posix(),'seed':c['seed'],'condition':c['condition']}
        need(job['program']==program and job['policy'] is None and job['case']==case,'job inputs differ')
        need(job['implementation']==self.m['implementation'] and job['manifest_sha256']==self.m['sha256'],'job provenance differs')
        need(job['out']==dest.relative_to(ROOT).as_posix() and job['budget_path']==(self.out/'budget').relative_to(ROOT).as_posix(),'job path differs')
        need(job['budget_owner']==self.m['budget_owner'] and job['budget_limits']==self.m['limits'],'budget ownership differs')
        receipt=self.claim(job['claim'],'rollout',digest({'program':program['sha256'],'case':case,'policy':None}))
        verify_seal(program)
        if program['sha256'] not in self.programs:validate_program(program);self.programs.add(program['sha256'])
        r=read(dest/'result.json') if (dest/'result.json').exists() else None;process=read(dest/'process.json')
        valid=runtime_valid(dest,r,process)
        rec={'job_sha256':sha(jp),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json') if r else None,
            'valid':valid,'model_result_hashes':{}}
        need(read(dest/'receipt.json')==rec and receipt['evidence_sha256']==sha(dest/'receipt.json'),'native receipt differs')
        costs={'env_steps':r.get('env_steps') if r else None,'public_state_queries':r.get('public_state_queries') if r else None,
            'episode_wall_s_including_model_wait':r.get('total_wall_s') if r else None}
        need(receipt['costs']==costs,'native costs differ')
        need(receipt['status']==(('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'),'native status differs')
        if r:
            for path,h in r['evidence_sha256'].items():need(sha(dest/path)==h,'native evidence drift: '+case['id']+'/'+path)
            need(r['program_sha256']==program['sha256'] and read(dest/'program.json')==program,'native program differs')
            need(r['implementation_sha256']==digest(self.m['implementation']) and r['model_calls']==r['model_tokens']==0,'runtime implementation/model accounting differs')
            if 'env_steps' in r:
                need(r['env_steps']==len(read(dest/'actions.json'))<=program['max_episode_steps'],'native actions/horizon differs')
                need(r['public_state_queries']==sum(e['name']=='view_env_state' for e in read(dest/'public_trace.json')),'query count differs')
        self.episodes.append({'path':case['id'],'task':program['task'],'source':program['source'],'seed':c['seed'],'condition':c['condition'],
            'valid':valid,'success':bool(valid and r['success']),'steps':costs['env_steps'],'queries':costs['public_state_queries']})
        return {'result':r,'valid':valid,'receipt':rec,'model_wall_s':0 if r else None,'result_path':(dest/'result.json').relative_to(self.out).as_posix()}

    def matrix(self,cases,label,operator,ref):
        apps={p:self.application(label,p,operator,ref) for p in sorted({c['program'] for c in cases})}
        rows={}
        for c in cases:
            app=apps[c['program']]
            rows[c['id']]=self.episode(c,label,app['program']) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        path=self.out/'matrices'/(label+'.json');need(read(path)==rows,'matrix differs: '+label);self.matrices.add(path)
        return rows

    def acquire(self,branch,stage,si,population,refs,models,records):
        cases={(c['program'],c['pair']):c for c in self.m['cases'] if c['split']=='search'};ids=sorted(population)
        for p in range(3):
            diagnosis=ActiveDiagnosis(models[f'p{p}']) if models else None;remaining=100*len(stage['pairs'])
            for pi in stage['pairs']:
                label=f'acquisition/{branch}/stage{si}/p{p}/pair{pi}';path=self.out/label/'decision.json';self.decisions.add(path)
                if stage['active'] and diagnosis is None:
                    need(read(path)=={'selected':None,'reason':'invalid_prediction','acquisition':'active'},'abstention differs');break
                if stage['active']:
                    decision=diagnosis.choose(remaining);selected=decision['selected']['experiment'] if decision['selected'] else None
                else:
                    rng=random.Random(self.m['random_schedule_seed']+p*100+pi);selected=ids[rng.randrange(len(ids))]
                    decision={'selected':{'experiment':selected},'reason':'frozen_random','candidate_ids':ids}
                decision.update(acquisition='active' if stage['active'] else 'random',remaining_step_ceiling=remaining)
                need(read(path)==decision,'acquisition choice/information gain differs')
                if selected is None:break
                c=cases[(p,pi)];parent=read(self.out/'parents'/f'{p}.json')
                app=self.application(label,p,population[selected],refs[selected])
                original=self.episode(c,label+'/original',parent)
                intervention=self.episode(c,label+'/intervention',app['program']) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
                value=pair_value(original,intervention);outcome=None
                if value is not None:
                    pair_check(original['result'],intervention['result'])
                    outcome=str(int(original['result']['success']))+str(int(intervention['result']['success']))
                record={'id':f'{branch}/p{p}/pair{pi}','program':p,'operator':selected,'outcome':outcome,'value':value,'valid':value is not None,
                    'acquisition':decision['acquisition'],'original':original,'intervention':intervention,'decision_sha256':sha(path)}
                pp=self.out/label/'pair.json';need(read(pp)==record,'paired evidence differs');self.pairs.add(pp);records.append(record)
                if value is None:break
                remaining-=original['result']['env_steps']+intervention['result']['env_steps']
                if diagnosis is not None:
                    update=diagnosis.observe(selected,outcome,pair_cluster=f'p{p}-pair{pi}',attempt_ids=[original['result']['id'],intervention['result']['id']],evidence_sha256=digest(record))
                    stop=diagnosis.stopping(**self.m['stopping']);post=self.out/label/'posterior.json'
                    need(read(post)=={'update':update,'stopping':stop},'posterior/stopping differs: '+label);self.posteriors.add(post)
                    if stop['stop']:break

    def branch(self,branch,context,initial,initial_ref):
        operators={o['id']:o for o in initial['operators']};refs={oid:initial_ref for oid in operators};population=dict(operators);records=[]
        for si,stage in enumerate(self.m['schedule'][branch]):
            if branch=='stack' and si==2:
                ranked=shortlist(records,operators,3);ids=ranked['selected'] or list(population);population={oid:operators[oid] for oid in ids}
                need(read(self.out/'learning'/branch/'frozen-library.json')=={'operators':population,'refs':{oid:refs[oid] for oid in population},
                    'passive_shortlist':ranked,'paired_evidence_sha256':digest(records)},'stack library was not frozen before active stage')
            if stage['evolve']:
                view={'context':context,'previous_operators':list(operators.values()),'prospective_feedback':evidence_view(self.out,records),
                    'instruction':'Two mutations and one merge; exactly three new distinct IDs. No selection or held-out outcomes are available.'}
                submitted,ref=self.proposal(f'{branch}/stage{si}-evolution',EVOLVE_SYSTEM,EVOLVE_TOOL,view,lambda v:validate_population(v,parents=list(operators),round_index=1))
                if submitted:
                    population={op['id']:op for op in submitted['operators']};operators.update(population);refs.update({oid:ref for oid in population});self.ancestries+=len(population)
            models=None
            if stage['active']:
                submitted,ref=self.proposal(f'{branch}/stage{si}-prediction',PREDICT_SYSTEM,prediction_tool(list(population)),
                    predict_view(self.out,context,population,records),lambda v:validate_predictions(v,list(population)))
                models=submitted['models'] if submitted else None
                if branch=='A' and si==0:
                    prediction=predicted_choice(models) if models else {'selected':None,'reason':'invalid_prediction'}
                    need(read(self.out/'selections/single_trace.json')=={'prediction':prediction,'proposal_ref':ref,
                        'operator':operators.get(prediction['selected']),'operator_ref':refs.get(prediction['selected']),
                        'selected_before_prospective_experiments':True},'single-trace choice used later outcomes')
            self.acquire(branch,stage,si,population,refs,models,records)
            need(read(self.out/'learning'/branch/f'stage{si}.json')=={'stage':stage,'population':population,'operators':operators,
                'refs':refs,'records':records,'prediction_model':models},'stage evidence/order differs')
        result={'shortlist':shortlist(records,operators,2),'operators':operators,'refs':refs,'records':records}
        need(read(self.out/'learning'/branch/'search-result.json')==result,'tested-only shortlist differs')
        self.branch_pair_counts[branch]=len(records);return result

    def run(self):
        out=self.out;m=self.m
        result=read(out/'results.json') if not self.search_only else None
        if result:need(result['status']=='finished' and result['manifest_sha256']==m['sha256'] and result['budget']==self.budget,'terminal report differs')
        context=read(out/'training-context.json');initial=read(out/'initial-operators.json');validate_population(initial,round_index=0)
        initial_ref={'path':(out/'initial-operators.json').relative_to(ROOT).as_posix(),'sha256':sha(out/'initial-operators.json')}
        selection_cases=[c for c in m['cases'] if c['split']=='selection'];evaluation_cases=[c for c in m['cases'] if c['split']=='evaluation']
        baseline=self.matrix(selection_cases,'selection/original',None,None);selections={}
        for branch in m['branches']:
            search=self.branch(branch,context,initial,initial_ref);scores={'original':fitness(baseline,baseline)}
            for oid in search['shortlist']['selected']:
                rows=self.matrix(selection_cases,f'selection/{branch}/{oid}',search['operators'][oid],search['refs'][oid]);scores[oid]=fitness(rows,baseline)
            selected=choose(scores);selection={'selected':selected,'scores':scores,'operator':search['operators'].get(selected),
                'operator_ref':search['refs'].get(selected),'search_result_sha256':sha(out/'learning'/branch/'search-result.json')}
            need(read(out/'selections'/(branch+'.json'))==selection,'independent selection differs');selections[branch]=selection
        selections['single_trace']=read(out/'selections/single_trace.json')
        need(read(out/'evaluation-plan.json')=={'selections':selections,'evaluation_used_for_selection':False},'deployment plan differs')
        if self.search_only:
            need({p for folder in ('acquisition','selection') for p in (out/folder).rglob('*-job.json')}==self.expected_jobs,'search job coverage differs')
            need({p.parent for p in (out/'search').rglob('claim.json')}==self.expected_proposals,'search request coverage differs')
            for folder,suffix,expected in [('acquisition','decision.json',self.decisions),('acquisition','pair.json',self.pairs),('acquisition','posterior.json',self.posteriors)]:
                need(set((out/folder).rglob(suffix))==expected,'unexpected acquisition artifact')
            return self.report(None)
        original=self.matrix(evaluation_cases,'evaluation/original',None,None);scores={'original':fitness(original,original)}
        for branch,selection in selections.items():
            rows=self.matrix(evaluation_cases,f'evaluation/{branch}',selection['operator'],selection['operator_ref']);scores[branch]=fitness(rows,original)
            for k,row in rows.items():
                if original[k]['valid'] and row['valid']:pair_check(original[k]['result'],row['result'])
        need(result['scores']==scores and result['selections']==selections,'final scores/selection differ')
        need(self.seen==set(self.claims),'unaccounted physical or model attempt')
        for folder,suffix,expected in [('acquisition','decision.json',self.decisions),('acquisition','pair.json',self.pairs),
            ('acquisition','posterior.json',self.posteriors),('applications','*.json',set(self.applications)),('matrices','*.json',self.matrices)]:
            need(set((out/folder).rglob(suffix))==expected,'unexpected/missing '+folder+' artifacts')
        actual_jobs={p for folder in ('acquisition','selection','evaluation') for p in (out/folder).rglob('*-job.json')}
        need(actual_jobs==self.expected_jobs,'unplanned execution jobs')
        need({p.parent for p in (out/'search').rglob('claim.json')}==self.expected_proposals,'unplanned model requests')
        for branch in m['branches']:
            ep=[e for e in self.episodes if e['path'].startswith(('acquisition/'+branch+'/', 'selection/'+branch+'/', 'evaluation/'+branch+'/'))]
            calls=[r for r in self.models if r['path'].startswith('search/'+branch+'/')]
            need(len(ep)<=m['branch_available_ceiling']['rollout'] and len(calls)<=m['branch_available_ceiling']['model_call'],'branch ceiling exceeded')
        return self.report(scores)

    def report(self,scores):
        return {'schema':'diagnosis-operator-factorial-audit-v1','audit_valid':True,'complete_valid':not self.search_only,
            'search_verified':True,'manifest_sha256':self.m['sha256'],
            'results_sha256':sha(self.out/'results.json') if not self.search_only else None,'auditor_sha256':sha(__file__),'physical_attempts':len(self.episodes),
            'invalid_executions':sum(not e['valid'] for e in self.episodes),'model_attempts':len(self.models),
            'known_tokens':sum(r['tokens']['total_tokens'] for r in self.models if r['tokens']),
            'unknown_token_attempts':sum(r['tokens'] is None for r in self.models),'simulation_steps':sum(e['steps'] or 0 for e in self.episodes),
            'state_queries':sum(e['queries'] or 0 for e in self.episodes),'branch_pairs':self.branch_pair_counts,
            'verified_evolved_operators':self.ancestries,'scores':scores,'episode_rows':self.episodes,'model_results':self.models,
            'scope':('training/search/independent selection only; held-out evaluation excluded' if self.search_only else
                'frozen learner-visible inputs, request reconstruction, active acquisition/posteriors, retained operator ancestry, paired full execution, independent selection and all 160 held-out cases per arm')+'; not calibrated causal identification or proof of cross-domain generality'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('root',type=Path);parser.add_argument('--out',type=Path,required=True);parser.add_argument('--search-only',action='store_true');args=parser.parse_args()
    try:report=Audit(args.root.resolve(),search_only=args.search_only).run()
    except Exception as exc:report={'audit_valid':False,'complete_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(args.out,report);print(json.dumps({k:v for k,v in report.items() if k not in ('episode_rows','model_results')}))
    return 0 if report['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
