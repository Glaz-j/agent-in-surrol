"""Counterexample-guided program/monitor/boundary search in native Python.

This scoped experiment adds learned check placement, which is absent from the
running frozen cell-boundary factorial. It does not change that experiment.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.boundary_learning.compiler import compile_layout
from repro.boundary_learning.proposal import SYSTEM,TOOL,validate_population
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose,request_bytes
from repro.monitor_factorial.learning import fitness,choose,archive
from repro.monitor_evolution.transport import public_cells
from repro.paired.suite import suite_lock
from scripts.run_monitor_factorial import implementation as factorial_implementation,execute_one,NOOP,NONE,FIXED,pair_check,points

PROGRAMS=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))
NO_CUT={'priority_expression':'0','max_new_boundaries':0}
ALL_CUT={'priority_expression':'move + grip + observe + both','max_new_boundaries':12}


def implementation():
    return {'factorial_dependencies':factorial_implementation(),
        'boundary_files':{p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__).resolve(),*sorted((ROOT/'repro/boundary_learning').glob('*.py'))]}}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False);cases=[];examples=[]
    prior=ROOT/'runs/monitor-factorial-v1-20261112'
    for i,(task,source) in enumerate(PROGRAMS):
        parent=original_program(source,task);write_new(out/'parents'/f'{i}.json',parent)
        examples.append({'program':[c['code'] for c in python_cells(parent['responses'])]})
        for split,seeds in (('development',(1080,)),('evaluation',(1081,1082))):
            for seed in seeds:
                for condition in ('clean','attenuation_strong'):
                    cases.append({'id':f'{split}-p{i}-s{seed}-{condition}','split':split,'program':i,'seed':seed,'condition':condition})
    failure=prior/'development/seed/always/development-p2-s1050-attenuation_strong'
    result=read(failure/'result.json')
    if result['success'] or result['error']:raise ValueError('expected valid historical failure')
    if sha(failure/'native_runtime/messages.json')!=result['evidence_sha256']['native_runtime/messages.json']:raise ValueError('historical public evidence drift')
    messages=read(failure/'native_runtime/messages.json')
    feedback=[m['content'] for m in messages if m.get('role')=='tool']
    context={'api_reference':read(prior/'training-context.json')['api_reference'],'programs':examples,
        'shared_seed_pair':read(prior/'seed-pair.json'),'known_missed_failure':{'program_index':2,'native_success':False,
            'executed_program':public_cells(read(failure/'program.json')),
            'public_feedback':[s[-4000:] for s in feedback[-3:]],'truncated':True},
        'objective':'Maximize native completion, then minimize .005*steps+.01*queries; inspect before costly or irreversible continuation.'}
    write_new(out/'training-context.json',context)
    inputs={p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*.json'))}
    m=seal({'schema':'boundary-learning-v1','cases':cases,'inputs':inputs,'implementation':implementation(),
        'prior_failure':{'path':failure.relative_to(ROOT).as_posix(),'result_sha256':sha(failure/'result.json')},
        'limits':{'model_call':2,'rollout':168},'rounds':2,'pairs_per_round':2,'workers':2,'watchdog_s':150,
        'model_timeout_s':75,'proposal_timeout_s':300,'budget_owner':'boundary_learning_v1',
        'selection':'eligible: exact no-check physical parity after splitting and complete checked development matrix; maximize successes, minimize regressions, maximize utility, lexical',
        'notes':['Original cell boundaries and source statement order remain; no cut inside compound statements.',
            'Learned priority expressions use only static public-call syntax features, never scene or task identities.',
            'At most 15 source cells including runtime, preserving the native 16-cell validator and reserving an online repair slot.',
            'Model proposes program, monitor and check-position rules together, with physical counterexamples in round two.',
            'Same candidate is tested with/without learned cuts and with/without checks, isolating placement effects.',
            'Development uses scene 1080; final evaluation uses 1081/1082, three PSM programs and two conditions.',
            'This expands contribution A; it does not replace multi-action B, full factorial, ECM or either other study.',
            'Fixed clean/strong physical conditions are not learned adversarial disturbance synthesis.',
            'Invalid proposals and executions retain cost. No response repair or hidden rerun. Shared historical learning cost is referenced separately.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'limits':m['limits']}))


def matrix(out,m,cases,label,pair,rule,policy,ledger,ref):
    plans={};rows={}
    for i in sorted({c['program'] for c in cases}):
        parent=read(out/'parents'/f'{i}.json')
        try:
            app={'program':parent} if pair is None else compile_layout(parent,pair,rule,ref)
            plans[i]=app['program']
        except Exception as exc:app={'compilation_error':type(exc).__name__}
        write_new(out/'applications'/label/f'{i}.json',app)
    def job(c):return c['id'],execute_one(out,m,c,label,plans[c['program']],policy,ledger)
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        rows.update(dict(pool.map(job,[c for c in cases if c['program'] in plans])))
    for c in cases:
        if c['id'] not in rows:rows[c['id']]={'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
    rows={c['id']:rows[c['id']] for c in cases};write_new(out/'matrices'/(label+'.json'),rows);return rows


def identical(out,left,right):
    if set(left)!=set(right):raise ValueError('parity case coverage differs')
    if not all(r['valid'] for r in [*left.values(),*right.values()]):return False
    for k,a in left.items():
        b=right[k];pair_check(a['result'],b['result'])
        for f in ('success','env_steps','public_state_queries'):
            if a['result'][f]!=b['result'][f]:return False
        for f in ('actions.json','final_state.json'):
            if read((out/a['result_path']).parent/f)!=read((out/b['result_path']).parent/f):return False
    return True


def feedback(out,records):
    views=[]
    for r in records.values():
        examples=[]
        keys=sorted(r['cut_checks'],key=lambda k:(bool(r['cut_checks'][k]['valid'] and r['cut_checks'][k].get('result') and r['cut_checks'][k]['result']['success']),k))
        for k in keys[:2]:
            row=r['cut_checks'][k]
            example={'valid':row['valid'],'success':row['result']['success'] if row.get('result') else False}
            if row.get('result_path'):
                d=(out/row['result_path']).parent
                if (d/'native_runtime/messages.json').exists():
                    public=[v['content'] for v in read(d/'native_runtime/messages.json') if v.get('role')=='tool']
                    example.update(public_feedback=[v[-3000:] for v in public[-2:]],truncated=True,
                        checkpoints=[{k:p[k] for k in ('index','step','features','allowed','remaining','last_action')} for p in points(out,row)])
            examples.append(example)
        views.append({'candidate':r['candidate'],'scores':r['scores'],'parity':r['parity'],'counterexamples':examples})
    return views


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish protocol before execution')
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    dev=[c for c in m['cases'] if c['split']=='development'];evaluation=[c for c in m['cases'] if c['split']=='evaluation'];records={}
    with suite_lock(out):
        original=matrix(out,m,dev,'parity/original',None,None,None,ledger,{'kind':'original'})
        split=matrix(out,m,dev,'parity/split',NOOP,ALL_CUT,NONE,ledger,{'kind':'maximal_cut_parity'})
        if not identical(out,original,split):raise RuntimeError('statement layout changes native physics or validity')
        write_new(out/'parity.json',{'valid':True,'episodes':12})
        for rnd in range(m['rounds']):
            view={'round':rnd,'context':read(out/'training-context.json'),'feedback':feedback(out,records)}
            write_new(out/'search'/f'view-{rnd}.json',view)
            raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
            if len(raw)>128000:raise ValueError('request cap exceeded')
            pd=out/'search'/f'proposal-{rnd}'
            result=propose(raw,TOOL,pd,ledger,lambda v:validate_population(v,used_ids=list(records)),api_key=key,timeout_s=m['proposal_timeout_s'])
            if result['status']!='valid_proposal':continue
            ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
            for candidate in read(pd/'submission.json')['pairs']:
                pid=candidate['id'];pair={k:v for k,v in candidate.items() if k!='boundary_rule'};rule=candidate['boundary_rule']
                variants={}
                for name,layout,policy in (('base_none',NO_CUT,NONE),('cut_none',rule,NONE),('base_checks',NO_CUT,FIXED),('cut_checks',rule,FIXED)):
                    variants[name]=matrix(out,m,dev,f'development/{pid}/{name}',pair,layout,policy,ledger,ref)
                parity=identical(out,variants['base_none'],variants['cut_none'])
                scores={k:fitness(v,original) for k,v in variants.items()}
                score={**scores['cut_checks'],'eligible':bool(parity and scores['cut_checks']['eligible'])}
                record={'candidate':candidate,'ref':ref,'parity':parity,'scores':scores,'selection_score':score,**variants}
                records[pid]=record;write_new(out/'learning'/pid/'record.json',record)
                print(json.dumps({'candidate':pid,'parity':parity,'scores':scores}),flush=True)
        scores={k:r['selection_score'] for k,r in records.items()};selected=choose(scores)
        write_new(out/'selection.json',{'selected':selected,'scores':scores,'pareto_archive':archive(scores)})
        if selected is None:
            write_new(out/'results.json',{'status':'no_eligible_candidate','budget':ledger.summary()});return
        r=records[selected];candidate=r['candidate'];pair={k:v for k,v in candidate.items() if k!='boundary_rule'}
        original=matrix(out,m,evaluation,'evaluation/original',None,None,None,ledger,{'kind':'original'})
        final={'original':original}
        for name,layout,policy in (('base_none',NO_CUT,NONE),('cut_none',candidate['boundary_rule'],NONE),('base_checks',NO_CUT,FIXED),('cut_checks',candidate['boundary_rule'],FIXED)):
            final[name]=matrix(out,m,evaluation,f'evaluation/{name}',pair,layout,policy,ledger,r['ref'])
        report={'status':'finished','manifest_sha256':m['sha256'],'selected':selected,
            'scores':{k:fitness(v,original) for k,v in final.items()},'evaluation_no_check_parity':identical(out,final['base_none'],final['cut_none']),
            'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({'finished':True,'scores':report['scores']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
