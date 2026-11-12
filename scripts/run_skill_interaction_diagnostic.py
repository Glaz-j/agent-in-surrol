"""Complete factorial interventions on two generated skill invocations.

Post-pilot diagnostic, with exposed selection seed 1215 identified explicitly.
Fresh seeds 1220/1221 assess whether an observed interaction repeats. This is
not a replacement for the independent continual-learning factorial.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.skill_learning.compiler import compile_skills
from repro.skill_learning.learning import select_invocations
from repro.skill_continual.interactions import compile_schedule,interaction_value
from scripts.run_skill_structure_preflight import entries
from scripts.run_monitor_factorial import execute_one
from scripts.run_skill_learning_pilot import implementation as learning_implementation
from repro.paired.suite import suite_lock

PRIOR='runs/skill-learning-pilot-v1-20261112'


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/skill_continual').glob('*.py'))]
    return {'skill_learning':learning_implementation(),'interaction_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    ap=ROOT/'results/skill-learning-pilot-v1-20261112/final-audit.json';audit=read(ap)
    if not audit['complete_valid']:raise ValueError('skill pilot audit incomplete')
    prior=ROOT/PRIOR
    if audit['results_sha256']!=sha(prior/'results.json'):raise ValueError('skill pilot evidence drift')
    out.mkdir(parents=True,exist_ok=False);candidates={}
    for path in sorted((prior/'learning').glob('*/record.json')):
        record=read(path);cid=path.parent.name
        candidates[cid]={k:record[k] for k in ('structure','versions','ref')}
        candidates[cid]['prior_record']={'path':path.relative_to(ROOT).as_posix(),'sha256':sha(path)}
    if not candidates:raise ValueError('no generated skills to diagnose')
    write_new(out/'candidates.json',candidates)
    for p in range(3):write_new(out/'parents'/f'{p}.json',read(prior/'parents'/f'{p}.json'))
    cases=[{'id':f'p{p}-s{seed}-{condition}','program':p,'seed':seed,'condition':condition,
        'exposed_selection_seed':seed==1215} for p in range(3) for seed in (1215,1220,1221) for condition in ('clean','attenuation_strong')]
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')}
    ceiling=len(candidates)*len(cases)*9
    m=seal({'schema':'skill-interaction-diagnostic-v1','implementation':implementation(),'inputs':inputs,'cases':cases,
        'prior_audit':{'path':ap.relative_to(ROOT).as_posix(),'sha256':sha(ap)},'limits':{'rollout':ceiling,'model_call':0},
        'budget_owner':'skill_interaction_diagnostic_v1','workers':2,'watchdog_s':150,'model_timeout_s':75,
        'notes':['Generated skill versions are immutable shared outputs from the audited component pilot.',
            'This diagnostic was motivated by selection failures after routing abstention and potentially non-additive skill effects.',
            'Seed 1215 is exposed selection data; seeds 1220/1221 are fresh. Their results must remain separate.',
            'For each program and structure, execute observed version zero, select at most two changed skill invocation sites, then all applicable single and pair version assignments.',
            'At most two versions per site: 1 baseline + 4 singles + 4 joint assignments = 9 whole episodes per case.',
            'Each assignment checks both dynamic invocation index and exact canonical skill; a branch change cannot patch another skill.',
            'A claimed interaction requires that both intended assignments were actually reached. Unreached plans remain recorded and charged.',
            'Interaction is U(both)-U(left)-U(right)+U(neither), with native completion minus .005*steps minus .01*queries.',
            'All executions start from the same paired initial state; no physics/Python rollback or model calls.',
            'Measured interaction is conditional on these code changes and scenes, not a proof of a general causal mechanism.',
            'Three-program manipulation diagnostic only. Continual task orders, independent A/B/stack/joint and flat/fixed/single-version controls remain required.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'limits':m['limits']}),flush=True)


def planned_entry_reached(out,row,schedule):
    if not row['valid']:return False
    observed=entries((out/row['result_path']).parent)
    return all(any(e['index']==s['index'] and e['skill']==s['skill'] and e['version']==s['version'] for e in observed) for s in schedule)


def run_case(out,m,c,cid,spec,ledger):
    label=cid+'/'+c['id'];parent=read(out/'parents'/f'{c["program"]}.json')
    ref={'kind':'skill_interaction_diagnostic','candidate':cid,'prior_record':spec['prior_record'],'manifest_sha256':m['sha256']}
    app=compile_skills(parent,spec['structure'],spec['versions'],ref,{'kind':'fixed','version':0})
    write_new(out/'applications'/label/'baseline.json',app)
    base=execute_one(out,m,c,label+'/baseline',app['program'],None,ledger)
    events=entries((out/base['result_path']).parent) if base['valid'] else []
    applicable=app['version_applications']
    events=[e for e in events if any(v['edits'] for v in applicable[e['skill']][1:])]
    points=select_invocations(events,2);options=[]
    for point in points:options.append([v['version'] for v in applicable[point['skill']][1:] if v['edits']])
    schedules={}
    for i,versions in enumerate(options):
        for v in versions:schedules[f'site{i}-v{v}']=[{'index':points[i]['index'],'skill':points[i]['skill'],'version':v}]
    if len(points)==2:
        for a,b in itertools.product(*options):schedules[f'joint-v{a}-v{b}']=[{'index':points[i]['index'],'skill':points[i]['skill'],'version':v} for i,v in enumerate((a,b))]
    write_new(out/'plans'/label/'plan.json',{'points':points,'options':options,'schedules':schedules})
    rows={};reached={}
    for name,schedule in schedules.items():
        app=compile_schedule(parent,spec['structure'],spec['versions'],ref,schedule)
        write_new(out/'applications'/label/(name+'.json'),app)
        row=execute_one(out,m,c,label+'/'+name,app['program'],None,ledger);rows[name]=row;reached[name]=planned_entry_reached(out,row,schedule)
    interactions=[]
    if len(points)==2:
        for a,b in itertools.product(*options):
            left=f'site0-v{a}';right=f'site1-v{b}';both=f'joint-v{a}-v{b}'
            attained=all(reached[k] for k in (left,right,both))
            value=interaction_value(base,rows[left],rows[right],rows[both]) if attained else None
            interactions.append({'left':left,'right':right,'joint':both,'assignments_reached':attained,'effect':value})
    record={'candidate':cid,'case':c,'baseline':base,'rows':rows,'reached':reached,'interactions':interactions}
    write_new(out/'comparisons'/cid/(c['id']+'.json'),record)
    print(json.dumps({'candidate':cid,'case':c['id'],'baseline_success':base['result']['success'] if base['result'] else None,'interactions':interactions}),flush=True)
    return record


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('input drift')
    if sha(ROOT/m['prior_audit']['path'])!=m['prior_audit']['sha256']:raise ValueError('prior audit drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish protocol before execution')
    candidates=read(out/'candidates.json')
    for spec in candidates.values():
        if sha(ROOT/spec['prior_record']['path'])!=spec['prior_record']['sha256']:raise ValueError('learned candidate drift')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    with suite_lock(out):
        jobs=[(c,cid,spec) for cid,spec in candidates.items() for c in m['cases']]
        with ThreadPoolExecutor(max_workers=m['workers']) as pool:records=list(pool.map(lambda j:run_case(out,m,*j,ledger),jobs))
        report={'schema':'skill-interaction-diagnostic-results-v1','status':'finished','manifest_sha256':m['sha256'],
            'comparison_sha256':{f'{r["candidate"]}/{r["case"]["id"]}':sha(out/'comparisons'/r['candidate']/(r['case']['id']+'.json')) for r in records},
            'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({'finished':True,'consumed':report['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true');a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
