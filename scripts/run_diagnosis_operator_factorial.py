"""Active diagnosis / operator evolution / independent stack / alternating joint.

Every branch uses prospective paired full-program experiments. The stack freezes
its operator library before active acquisition; joint updates it from active
evidence. Historical operators are disclosed shared initialization, not new gains.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.diagnosis_operator.learning import BRANCHES,schedule,public_feedback,pair_value,shortlist,predicted_choice
from repro.diagnosis_operator.proposal import EVOLVE_SYSTEM,PREDICT_SYSTEM,prediction_tool,validate_predictions
from repro.operator_learning.edits import apply_operator
from repro.operator_learning.proposal import TOOL as EVOLVE_TOOL,validate_population
from repro.program_learning.active import ActiveDiagnosis
from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes,propose
from repro.monitor_factorial.learning import fitness,choose
from repro.paired.suite import TASKS,suite_lock
from scripts.run_monitor_factorial import execute_one,pair_check,implementation as execution_implementation

DEV=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))
PRIOR='runs/operator-learning-pilot-v1-20261112'


def implementation():
    paths=[Path(__file__).resolve(),*sorted((ROOT/'repro/diagnosis_operator').glob('*.py')),
        *sorted((ROOT/'repro/operator_learning').glob('*.py')),
        ROOT/'repro/program_learning/active.py',ROOT/'repro/program_learning/proposals.py']
    return {'execution':execution_implementation(),'diagnosis_operator_files':{p.relative_to(ROOT).as_posix():sha(p) for p in paths}}


def prepare(out):
    audit=read(ROOT/'results/operator-learning-pilot-v1-20261112/final-audit.json')
    if not audit['complete_valid']:raise ValueError('shared operators require completed audit')
    if sha(ROOT/PRIOR/'results.json')!=audit['results_sha256']:raise ValueError('audited operator results drift')
    prior_manifest=verify_seal(read(ROOT/PRIOR/'manifest.json'))
    for p,h in prior_manifest['input_sha256'].items():
        if sha(ROOT/PRIOR/p)!=h:raise ValueError('historical operator context drift')
    if sha(ROOT/PRIOR/'proposals/round0/submission.json')!=read(ROOT/PRIOR/'proposals/round0/result.json')['submission_sha256']:
        raise ValueError('shared operator proposal drift')
    out.mkdir(parents=True,exist_ok=False)
    seed=read(ROOT/PRIOR/'proposals/round0/submission.json');validate_population(seed,round_index=0)
    write_new(out/'initial-operators.json',seed)
    historical=read(ROOT/PRIOR/'learner-view.json');programs=[];refs={}
    for i,(task,source) in enumerate(DEV):
        parent=original_program(source,task);write_new(out/'parents'/f'{i}.json',parent)
        trace=ROOT/'runs/program-learning-preflight-v1-20261112'/f'{task}_r{source}_repeat0'
        result=read(trace/'result.json')
        if result['success'] or result['error']:raise ValueError('historical diagnostic source must be a valid failure')
        if sha(trace/'native_runtime/messages.json')!=result['evidence_sha256']['native_runtime/messages.json']:raise ValueError('historical feedback drift')
        programs.append({'program':f'p{i}','code':[c['code'] for c in python_cells(parent['responses'])],
            'public_failure':public_feedback(trace,5000),'native_success':False})
        refs[trace.relative_to(ROOT).as_posix()]={'result':sha(trace/'result.json'),'messages':sha(trace/'native_runtime/messages.json')}
    patch_keys=('id','before','after','original_native_success','repaired_native_success')
    context={'api_reference':historical['api_reference'].split('# Operating knowledge:')[0],'programs':programs,
        'historical_verified_patches':[{k:e[k] for k in patch_keys} for e in historical['verified_examples']],
        'objective':'native completion without regressions; paired value = success difference - .005*extra steps - .01*extra public queries',
        'visibility':'Historical examples shared; prospective feedback confined to each branch. Selection and transfer outcomes are never proposal inputs.'}
    write_new(out/'training-context.json',context)
    cases=[]
    for p in range(3):
        for pair in range(4):
            condition='clean' if pair%2==0 else 'attenuation_strong'
            cases.append({'id':f'search-p{p}-pair{pair}','split':'search','program':p,'pair':pair,'seed':1102+pair,'condition':condition})
        for index,condition in enumerate(('clean','attenuation_strong')):
            cases.append({'id':f'selection-p{p}-{condition}','split':'selection','program':p,'seed':1110+index,'condition':condition})
    for ti,task in enumerate(TASKS):
        source={'NeedlePick':2,'PegTransfer':2,'BiPegTransfer':0}.get(task,0)
        pi=3+ti;write_new(out/'parents'/f'{pi}.json',original_program(source,task))
        for seed_value in range(1120,1130):
            for condition in (('clean','attenuation_strong') if ti<6 else ('clean',)):
                cases.append({'id':f'evaluation-p{pi}-s{seed_value}-{condition}','split':'evaluation',
                    'program':pi,'seed':seed_value,'condition':condition})
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')}
    m=seal({'schema':'diagnosis-operator-factorial-v1','implementation':implementation(),'inputs':inputs,
        'historical_failure_refs':refs,'shared_operator_audit':{'path':'results/operator-learning-pilot-v1-20261112/final-audit.json',
            'sha256':sha(ROOT/'results/operator-learning-pilot-v1-20261112/final-audit.json')},
        'shared_operator_proposal':{'path':PRIOR+'/proposals/round0/submission.json','sha256':sha(ROOT/PRIOR/'proposals/round0/submission.json')},
        'cases':cases,'branches':list(BRANCHES),'schedule':{b:schedule(b) for b in BRANCHES},
        'limits':{'rollout':1320,'model_call':12},'budget_owner':'diagnosis_operator_factorial_v1',
        'branch_available_ceiling':{'rollout':196,'model_call':4},'workers':2,'watchdog_s':150,'model_timeout_s':75,'proposal_timeout_s':300,
        'stopping':{'min_pairs':2,'posterior_threshold':.95},'random_schedule_seed':9182,
        'notes':['A = active acquisition from a fixed historically learned operator library; B = operator evolution from passive paired trials.',
            'Random-fixed library control and single-trace predicted library choice are included. A-only does not induce new operators.',
            'Stack uses two passive evolution stages, freezes operators, then runs two active stages with no operator feedback.',
            'Joint alternates evolution, active prediction/acquisition, then evolves again from that active evidence.',
            'Each branch has 12 pair slots: three programs x four fresh scenes, each pair pays two full native executions.',
            'Pair stages consume the same scene slots in every branch. Models may abstain or fail, retaining actual cost.',
            'Common ceilings are not equal consumed budgets: A/B use at most two requests, stack/joint four, random zero.',
            'At most two prospectively tested operators per branch enter six independent selection cases; baseline always included.',
            'Validation data select among that frozen shortlist, never revise proposals. Transfer remains unopened until all selections exist.',
            'Evaluation: ten tasks x ten clean scenes, plus six PSM tasks x ten strong scenes = 160 cases per deployment arm.',
            'Training has three task programs. Evaluation holds out seven task families and another source for each trained family.',
            'New learner prompts use the public PSM API contract before the operating-knowledge sections. Historical shared operators used the full earlier prompt.',
            'ECM source programs are evaluated for coverage and regressions; unchanged/no-match outcomes do not demonstrate camera repair transfer.',
            'Researcher exposure to historical SurRoL results remains; holdout refers to this learner.',
            'Single-trace control chooses a library operator from the first A prediction, before prospective physical outcomes.',
            'Unrestricted direct repair and text/whole-code retrieval controls remain separate required comparisons.',
            'Local call-expression grammar and fixed physical conditions are explicit limits, not general causal identification.',
            'No runtime model calls, evaluator changes, simulator restore, hidden retry or hand-repair. Historical initialization costs remain separate.',
            'The three-study goal, learned skill structure/version routing and broader generality remain incomplete.']})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':True,'sha256':m['sha256'],'limits':m['limits'],'evaluation_cases':160}),flush=True)


def application(out,label,p,parent,operator,ref):
    try:app={'status':'original','program':parent,'edits':[]} if operator is None else apply_operator(parent,operator,ref)
    except Exception as exc:app={'status':'invalid_application','error_type':type(exc).__name__}
    write_new(out/'applications'/label/f'{p}.json',app);return app


def matrix(out,m,cases,label,operator,ref,ledger):
    apps={p:application(out,label,p,read(out/'parents'/f'{p}.json'),operator,ref) for p in sorted({c['program'] for c in cases})}
    def run(c):
        app=apps[c['program']]
        if 'program' not in app:return c['id'],{'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        return c['id'],execute_one(out,m,c,label,app['program'],None,ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(run,cases))
    write_new(out/'matrices'/(label+'.json'),rows);return rows


def evidence_view(out,records):
    public=[]
    for r in records:
        public.append({k:r[k] for k in ('program','operator','outcome','value','valid','acquisition')})
    ordered=sorted(records,key=lambda r:(0 if r['outcome']=='10' else 1 if r['outcome']=='01' else 2,-abs(r['value'] or 0),r['id']))
    examples=[]
    for r in ordered[:2]:
        example={k:r[k] for k in ('program','operator','outcome','value','valid')}
        for variant in ('original','intervention'):
            row=r[variant]
            if row.get('result_path'):
                path=(out/row['result_path']).parent
                example[variant]={'executed_program_sha256':read(path/'program.json')['sha256'],
                    'public_feedback':public_feedback(path,4500)}
        examples.append(example)
    return {'paired_outcomes':public,'examples':examples,'selection_and_evaluation_outcomes_included':False}


def request(out,m,label,system,tool,view,validator,ledger,key):
    write_new(out/'search'/label/'view.json',view)
    raw=request_bytes([{'role':'system','content':system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],tool)
    if len(raw)>128000:raise ValueError('frozen request byte cap exceeded')
    pd=out/'search'/label/'proposal'
    result=propose(raw,tool,pd,ledger,validator,api_key=key,timeout_s=m['proposal_timeout_s'])
    print(json.dumps({'proposal':label,'status':result['status'],'tokens':result['tokens']}),flush=True)
    return (read(pd/'submission.json') if result['status']=='valid_proposal' else None,
        {'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')} if result['status']=='valid_proposal' else None)


def predict_view(out,context,population,records):
    applicability={}
    for p in range(3):
        parent=read(out/'parents'/f'{p}.json');applicability[f'p{p}']={}
        for oid,op in population.items():
            try:
                app=apply_operator(parent,op,{'kind':'prediction_interface'})
                applicability[f'p{p}'][oid]={'status':app['status'],'edit_count':len(app['edits']),
                    'match_sites':[{k:e[k] for k in ('rule','cell','line','column')} for e in app['edits']]}
            except Exception as exc:applicability[f'p{p}'][oid]={'status':'invalid_application','error_type':type(exc).__name__}
    return {'context':{k:context[k] for k in ('api_reference','programs','objective','visibility')},
        'operators':list(population.values()),'applicability':applicability,'prospective_feedback':evidence_view(out,records)}


def acquire(out,m,branch,stage,stage_index,population,refs,models,records,ledger):
    cases={(c['program'],c['pair']):c for c in m['cases'] if c['split']=='search'}
    ids=sorted(population)
    def per_program(p):
        diagnosis=ActiveDiagnosis(models[f'p{p}']) if models else None
        local=[];remaining=100*len(stage['pairs'])
        for pair_index in stage['pairs']:
            label=f'acquisition/{branch}/stage{stage_index}/p{p}/pair{pair_index}'
            if stage['active']:
                if diagnosis is None:
                    write_new(out/label/'decision.json',{'selected':None,'reason':'invalid_prediction','acquisition':'active'});break
                decision=diagnosis.choose(remaining)
                selected=decision['selected']['experiment'] if decision['selected'] else None
            else:
                rng=random.Random(m['random_schedule_seed']+p*100+pair_index)
                selected=ids[rng.randrange(len(ids))]
                decision={'selected':{'experiment':selected},'reason':'frozen_random','candidate_ids':ids}
            decision.update(acquisition='active' if stage['active'] else 'random',remaining_step_ceiling=remaining)
            write_new(out/label/'decision.json',decision)
            if selected is None:break
            case=cases[(p,pair_index)];parent=read(out/'parents'/f'{p}.json')
            app=application(out,label,p,parent,population[selected],refs[selected])
            original=execute_one(out,m,case,label+'/original',parent,None,ledger)
            if 'program' in app:intervention=execute_one(out,m,case,label+'/intervention',app['program'],None,ledger)
            else:intervention={'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
            value=pair_value(original,intervention);outcome=None
            if value is not None:
                pair_check(original['result'],intervention['result'])
                outcome=str(int(original['result']['success']))+str(int(intervention['result']['success']))
            record={'id':f'{branch}/p{p}/pair{pair_index}','program':p,'operator':selected,'outcome':outcome,
                'value':value,'valid':value is not None,'acquisition':decision['acquisition'],
                'original':original,'intervention':intervention,'decision_sha256':sha(out/label/'decision.json')}
            write_new(out/label/'pair.json',record);local.append(record)
            # Unknown/fault cost spends the remaining local diagnostic allowance.
            if value is None:break
            remaining-=original['result']['env_steps']+intervention['result']['env_steps']
            if diagnosis is not None:
                update=diagnosis.observe(selected,outcome,pair_cluster=f'p{p}-pair{pair_index}',
                    attempt_ids=[original['result']['id'],intervention['result']['id']],evidence_sha256=digest(record))
                stop=diagnosis.stopping(**m['stopping'])
                write_new(out/label/'posterior.json',{'update':update,'stopping':stop})
                if stop['stop']:break
        return local
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:groups=list(pool.map(per_program,range(3)))
    records.extend(r for group in groups for r in group)


def branch_search(out,m,branch,context,initial,initial_ref,ledger,key):
    operators={o['id']:o for o in initial['operators']};refs={oid:initial_ref for oid in operators}
    population=dict(operators);records=[]
    for si,stage in enumerate(m['schedule'][branch]):
        if branch=='stack' and si==2:
            ranked=shortlist(records,operators,3)
            ids=ranked['selected'] or list(population)
            population={oid:operators[oid] for oid in ids}
            write_new(out/'learning'/branch/'frozen-library.json',{'operators':population,'refs':{oid:refs[oid] for oid in population},
                'passive_shortlist':ranked,'paired_evidence_sha256':digest(records)})
        if stage['evolve']:
            view={'context':context,'previous_operators':list(operators.values()),'prospective_feedback':evidence_view(out,records),
                'instruction':'Two mutations and one merge; exactly three new distinct IDs. No selection or held-out outcomes are available.'}
            submitted,ref=request(out,m,f'{branch}/stage{si}-evolution',EVOLVE_SYSTEM,EVOLVE_TOOL,view,
                lambda value:validate_population(value,parents=list(operators),round_index=1),ledger,key)
            if submitted:
                population={op['id']:op for op in submitted['operators']};operators.update(population)
                refs.update({oid:ref for oid in population})
        models=None
        if stage['active']:
            tool=prediction_tool(list(population));view=predict_view(out,context,population,records)
            submitted,ref=request(out,m,f'{branch}/stage{si}-prediction',PREDICT_SYSTEM,tool,view,
                lambda value:validate_predictions(value,list(population)),ledger,key)
            models=submitted['models'] if submitted else None
            if branch=='A' and si==0:
                prediction=predicted_choice(models) if models else {'selected':None,'reason':'invalid_prediction'}
                write_new(out/'selections/single_trace.json',{'prediction':prediction,'proposal_ref':ref,
                    'operator':operators.get(prediction['selected']),'operator_ref':refs.get(prediction['selected']),
                    'selected_before_prospective_experiments':True})
        acquire(out,m,branch,stage,si,population,refs,models,records,ledger)
        write_new(out/'learning'/branch/f'stage{si}.json',{'stage':stage,'population':population,'operators':operators,
            'refs':refs,'records':records,'prediction_model':models})
    selected=shortlist(records,operators,2)
    result={'shortlist':selected,'operators':operators,'refs':refs,'records':records}
    write_new(out/'learning'/branch/'search-result.json',result);return result


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for path,h in m['inputs'].items():
        if sha(out/path)!=h:raise ValueError('input drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish frozen protocol before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    context=read(out/'training-context.json');initial=read(out/'initial-operators.json')
    initial_ref={'path':(out/'initial-operators.json').relative_to(ROOT).as_posix(),'sha256':sha(out/'initial-operators.json')}
    selection_cases=[c for c in m['cases'] if c['split']=='selection'];evaluation_cases=[c for c in m['cases'] if c['split']=='evaluation']
    selections={}
    with suite_lock(out):
        baseline=matrix(out,m,selection_cases,'selection/original',None,None,ledger)
        if not all(r['valid'] for r in baseline.values()):raise RuntimeError('original selection execution invalid; evidence retained')
        for branch in m['branches']:
            result=branch_search(out,m,branch,context,initial,initial_ref,ledger,key)
            scores={'original':fitness(baseline,baseline)}
            for oid in result['shortlist']['selected']:
                rows=matrix(out,m,selection_cases,f'selection/{branch}/{oid}',result['operators'][oid],result['refs'][oid],ledger)
                scores[oid]=fitness(rows,baseline)
            selected=choose(scores)
            selection={'selected':selected,'scores':scores,'operator':result['operators'].get(selected),
                'operator_ref':result['refs'].get(selected),'search_result_sha256':sha(out/'learning'/branch/'search-result.json')}
            write_new(out/'selections'/(branch+'.json'),selection);selections[branch]=selection
        single=read(out/'selections/single_trace.json');selections['single_trace']=single
        write_new(out/'evaluation-plan.json',{'selections':selections,'evaluation_used_for_selection':False})
        original=matrix(out,m,evaluation_cases,'evaluation/original',None,None,ledger)
        scores={'original':fitness(original,original)}
        for branch,selection in selections.items():
            rows=matrix(out,m,evaluation_cases,f'evaluation/{branch}',selection['operator'],selection['operator_ref'],ledger)
            scores[branch]=fitness(rows,original)
        report={'schema':'diagnosis-operator-factorial-results-v1','status':'finished','manifest_sha256':m['sha256'],
            'scores':scores,'selections':selections,'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({'finished':True,'scores':scores,'consumed':report['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
