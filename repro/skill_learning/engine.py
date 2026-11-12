"""Native executions and full-prefix interventions for skill structure learning.

The study runner supplies frozen train/selection/evaluation splits and budgets.
This module never resets a live episode or substitutes recorded robot actions.
"""
from concurrent.futures import ThreadPoolExecutor

from repro.program_learning.artifacts import read,write_new,sha,digest
from repro.program_learning.proposals import request_bytes,propose
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_factorial import execute_one
from scripts.run_skill_structure_preflight import entries
from .compiler import compile_skills
from .routing import fit_router
from .learning import select_invocations,intervention_sample,structural_profile


def request(out,m,label,system,tool,view,validator,ledger,key):
    import json
    base=out/'search'/label;write_new(base/'view.json',view)
    raw=request_bytes([{'role':'system','content':system},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],tool)
    if len(raw)>128000:raise ValueError('frozen proposal byte cap exceeded')
    result=propose(raw,tool,base/'proposal',ledger,validator,api_key=key,timeout_s=m['proposal_timeout_s'])
    ref={'path':(base/'proposal/submission.json').relative_to(out).as_posix(),'sha256':sha(base/'proposal/submission.json')} if result['status']=='valid_proposal' else None
    return (read(base/'proposal/submission.json') if ref else None),ref


def application(out,label,p,structure,versions,policy,ref):
    parent=read(out/'parents'/f'{p}.json')
    try:app={'program':parent} if structure is None else compile_skills(parent,structure,versions,ref,policy)
    except Exception as exc:app={'compilation_error':type(exc).__name__}
    write_new(out/'applications'/label/f'{p}.json',app);return app


def matrix(out,m,cases,label,structure,versions,policy,ref,ledger):
    apps={p:application(out,label,p,structure,versions,policy,ref) for p in sorted({c['program'] for c in cases})}
    def job(c):
        app=apps[c['program']]
        row=execute_one(out,m,c,label,app['program'],None,ledger) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        return c['id'],row
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(job,cases))
    write_new(out/'matrices'/(label+'.json'),rows);return rows,apps


def fit_from_interventions(out,m,cases,label,structure,versions,ref,ledger):
    controls,apps=matrix(out,m,cases,label+'/observed-v0',structure,versions,{'kind':'fixed','version':0},ref,ledger)
    selected={};jobs=[]
    for c in cases:
        row=controls[c['id']]
        available=entries((out/row['result_path']).parent) if row['valid'] else []
        # Only changed skill bodies are candidate interventions. Identity
        # variants cannot generate causal repair data or consume probe slots.
        changes=apps[c['program']].get('version_applications',{})
        available=[e for e in available if any(v['edits'] for v in changes.get(e['skill'],[])[1:])]
        selected[c['id']]=select_invocations(available,m['invocation_cap_per_case'])
        for event in selected[c['id']]:
            for version in range(1,len(versions)+1):
                if not changes[event['skill']][version]['edits']:continue
                jobs.append((c,event,version))
    write_new(out/'learning'/label/'invocation-selection.json',selected)
    def probe(job):
        c,event,version=job;name=f'{label}/probe-{c["id"]}-i{event["index"]}-v{version}'
        policy={'kind':'probe','index':event['index'],'version':version}
        app=application(out,name,c['program'],structure,versions,policy,ref)
        row=execute_one(out,m,c,name,app['program'],None,ledger) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        sample,reason=intervention_sample(out,controls[c['id']],row,event,version,name,c['id'])
        return {'case':c['id'],'entry':event,'version':version,'row':row,'sample':sample,'excluded_reason':reason}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:probes=list(pool.map(probe,jobs))
    samples=[p['sample'] for p in probes if p['sample'] is not None];model=fit_router(samples)
    graph_rows=[{'program':p,'graph':app['graph']} for p,app in apps.items() if 'graph' in app]
    record={'structure':structure,'versions':versions,'ref':ref,'controls':controls,'selected':selected,
        'probes':probes,'samples':samples,'model':model,'profile':structural_profile(graph_rows),
        'scope':'single-invocation full-program interventions; multiple selected invocations require independent validation'}
    write_new(out/'learning'/label/'record.json',record);return record


def policy(model,threshold=0.):
    return {'kind':'learned','models':model['models'],'threshold':threshold}


def selection_score(rows,reference,profile,*,description_weight):
    if description_weight<0:raise ValueError('negative description penalty')
    score=fitness(rows,reference)
    score.update(structure_description_characters=profile['canonical_definition_characters'],
        cross_program_skills=profile['cross_program_skills'],
        penalized_utility=score['utility']-description_weight*profile['canonical_definition_characters'])
    return score


def select(scores):
    candidates=[key for key,s in scores.items() if s['eligible']]
    return min(candidates,key=lambda key:(-scores[key]['successes'],scores[key]['regressions'],-scores[key]['penalized_utility'],key)) if candidates else None
