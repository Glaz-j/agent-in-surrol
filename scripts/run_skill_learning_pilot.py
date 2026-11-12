"""Actual Astra structure/body proposals and physical competence interventions.

This component pilot precedes separate A/B/stack/joint continual-task studies.
Its two deployment selections share candidate data, explicitly not a factorial.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.budget import BudgetLedger
from repro.monitor_factorial.learning import fitness
from repro.paired.suite import TASKS,suite_lock
from repro.skill_learning import engine
from repro.skill_learning.proposal import STRUCTURE_TOOL,VERSION_TOOL,STRUCTURE_SYSTEM,VERSION_SYSTEM,validate_structures,validate_versions,template_library
from scripts.run_skill_structure_preflight import implementation as preflight_implementation

DEV=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/skill_learning').glob('*.py')),
        ROOT/'repro/diagnosis_operator/learning.py',ROOT/'repro/program_learning/proposals.py']
    return {'preflight':preflight_implementation(),'skill_learning_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    audit_path=ROOT/'results/skill-structure-preflight-v1-20261112/final-audit.json';audit=read(audit_path)
    if not audit['audit_valid'] or not audit['complete_parity']:raise ValueError('native skill parity not established')
    prior_manifest=read(ROOT/'runs/skill-structure-preflight-v1-20261112/manifest.json')
    if prior_manifest['implementation']!=preflight_implementation():raise ValueError('parity implementation drift')
    if sha(ROOT/'runs/skill-structure-preflight-v1-20261112/results.json')!=audit['results_sha256']:raise ValueError('parity evidence drift')
    out.mkdir(parents=True,exist_ok=False);cases=[]
    context=read(ROOT/'runs/diagnosis-operator-factorial-v1-20261112/training-context.json')
    # The shared historical failed traces are exposed and charged in the prior
    # studies. They do not contain this pilot's new selection/evaluation seeds.
    write_new(out/'training-context.json',{k:context[k] for k in ('api_reference','programs','objective','visibility')})
    for p,(task,source) in enumerate(DEV):
        write_new(out/'parents'/f'{p}.json',original_program(source,task))
        for split,seeds in (('development',(1210,1211)),('selection',(1214,1215))):
            for seed in seeds:
                for condition in ('clean','attenuation_strong'):
                    cases.append({'id':f'{split}-p{p}-s{seed}-{condition}','split':split,'program':p,'seed':seed,'condition':condition})
    for ti,task in enumerate(TASKS):
        p=3+ti;source={'NeedlePick':2,'PegTransfer':2,'BiPegTransfer':0}.get(task,0)
        write_new(out/'parents'/f'{p}.json',original_program(source,task))
        for seed in (1216,1217):
            for condition in (('clean','attenuation_strong') if ti<6 else ('clean',)):
                cases.append({'id':f'evaluation-p{p}-s{seed}-{condition}','split':'evaluation','program':p,'seed':seed,'condition':condition})
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*.json')}
    m=seal({'schema':'skill-learning-pilot-v1','implementation':implementation(),'inputs':inputs,'cases':cases,
        'parity_audit':{'path':audit_path.relative_to(ROOT).as_posix(),'sha256':sha(audit_path)},
        'historical_context':{'path':'runs/diagnosis-operator-factorial-v1-20261112/training-context.json','sha256':sha(ROOT/'runs/diagnosis-operator-factorial-v1-20261112/training-context.json')},
        'limits':{'rollout':312,'model_call':3},'budget_owner':'skill_learning_pilot_v1','workers':2,'watchdog_s':150,
        'model_timeout_s':75,'proposal_timeout_s':300,'invocation_cap_per_case':2,'description_weight':.000001,
        'notes':['Astra proposes two generic skill structures, then two full Python skill-body versions per accepted structure.',
            'Development: three programs x two fresh scenes x clean/strong = 12 cases per structure.',
            'At most two changed skill invocation sites per case and two competing versions, each probed by a complete new execution.',
            'Competence uses paired task utility differences and scene-weighted ridge regression, minimum two scene clusters.',
            'Policy observes only the declared public features; unseen skills/out-of-support states use original version zero.',
            'Independent selection: 12 cases; compare both fixed versions and learned routing. Original program always eligible.',
            'Fixed and routed deployment independently select from shared proposals. This is a component pilot, NOT independent A/B/stack/joint fitting.',
            'Final evaluation: 10 tasks x 2 clean seeds plus 6 manipulation tasks x 2 strong seeds = 32 cases per arm.',
            'Native flat baseline, selected single version, selected routed structure: 96 held-out physical executions.',
            'At most 300 scheduled executions; hard ledger ceiling 312 preserves an explicit upper bound, without retries.',
            'Structures chosen from generic AST cut rules; full bodies are not restricted to call-argument edits.',
            'Interface-preserving rewrites do not prove physical correctness. Failed/invalid proposals and executions remain charged.',
            'Historical training sources are shared exposed initialization. Held-out means withheld from this learner, not unknown to researchers.',
            'No independent risk calibration or causal identification claim. Local single-invocation effects need not compose.',
            'Multiple task orders, continual old-task evaluation, all four factorial arms and broader task transfer remain required.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'sha256':m['sha256'],'limits':m['limits']}),flush=True)


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('frozen input drift')
    for key in ('parity_audit','historical_context'):
        if sha(ROOT/m[key]['path'])!=m[key]['sha256']:raise ValueError('shared evidence drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:raise ValueError('publish protocol before execution')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    parents=[read(out/'parents'/f'{p}.json') for p in range(3)];context=read(out/'training-context.json')
    development=[c for c in m['cases'] if c['split']=='development'];selection=[c for c in m['cases'] if c['split']=='selection'];evaluation=[c for c in m['cases'] if c['split']=='evaluation']
    with suite_lock(out):
        original,_=engine.matrix(out,m,selection,'selection/original',None,[],None,None,ledger)
        if not all(r['valid'] for r in original.values()):raise RuntimeError('invalid selection baseline; evidence retained')
        structures,structure_ref=engine.request(out,m,'structures',STRUCTURE_SYSTEM,STRUCTURE_TOOL,
            {'context':context,'previous_structures':[],'prior_structural_feedback':[]},lambda v:validate_structures(v,parents),ledger,key)
        candidates={};fixed_scores={};routed_scores={}
        base_profile={'canonical_definition_characters':0,'cross_program_skills':0}
        base_score=engine.selection_score(original,original,base_profile,description_weight=m['description_weight'])
        fixed_scores['original']=base_score;routed_scores['original']=base_score
        for entry in structures['structures'] if structures else []:
            sid=entry['id'];structure=entry['structure'];templates,graphs=template_library(parents,structure)
            write_new(out/'interfaces'/f'{sid}.json',{'templates':templates,'graphs':graphs,'structure_ref':structure_ref})
            versions,version_ref=engine.request(out,m,sid+'/versions',VERSION_SYSTEM,VERSION_TOOL,
                {'context':context,'structure':entry,'canonical_templates':templates,'source_bindings':graphs,'retained_versions':[]},
                lambda v:validate_versions(v,templates,parents,structure),ledger,key)
            if versions is None:continue
            variants=versions['versions'];ref={'structure':structure_ref,'versions':version_ref,'candidate':sid}
            record=engine.fit_from_interventions(out,m,development,sid,structure,variants,ref,ledger)
            for vi in (1,2):
                label=sid+'/fixed'+str(vi);pol={'kind':'fixed','version':vi}
                rows,_=engine.matrix(out,m,selection,'selection/'+label,structure,variants,pol,ref,ledger)
                fixed_scores[label]=engine.selection_score(rows,original,record['profile'],description_weight=m['description_weight'])
                candidates[label]={'structure':structure,'versions':variants,'policy':pol,'ref':ref}
            label=sid+'/routed';pol=engine.policy(record['model'])
            rows,_=engine.matrix(out,m,selection,'selection/'+label,structure,variants,pol,ref,ledger)
            routed_scores[label]=engine.selection_score(rows,original,record['profile'],description_weight=m['description_weight'])
            candidates[label]={'structure':structure,'versions':variants,'policy':pol,'ref':ref}
            print(json.dumps({'candidate':sid,'paired_samples':len(record['samples']),'supported_skills':len(record['model']['models']),
                'profile':record['profile'],'routed_selection':routed_scores[label]}),flush=True)
        selections={arm:{'selected':engine.select(scores),'scores':scores} for arm,scores in (('fixed',fixed_scores),('routed',routed_scores))}
        original_spec={'structure':None,'versions':[],'policy':None,'ref':None};plan={'original':original_spec}
        for arm,item in selections.items():plan[arm]=candidates.get(item['selected'],original_spec)
        write_new(out/'selections.json',selections);write_new(out/'evaluation-plan.json',plan)
        original_eval,_=engine.matrix(out,m,evaluation,'evaluation/original',None,[],None,None,ledger);scores={'original':fitness(original_eval,original_eval)}
        for arm in ('fixed','routed'):
            spec=plan[arm];rows,_=engine.matrix(out,m,evaluation,'evaluation/'+arm,spec['structure'],spec['versions'],spec['policy'],spec['ref'],ledger)
            scores[arm]=fitness(rows,original_eval)
        report={'schema':'skill-learning-pilot-results-v1','status':'finished','manifest_sha256':m['sha256'],'scores':scores,'selections':selections,'budget':ledger.summary(),'notes':m['notes']}
        write_new(out/'results.json',report);print(json.dumps({'finished':True,'scores':scores,'consumed':report['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true');a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if a.run else prepare(out)


if __name__=='__main__':main()
