"""Validate both frozen interventions on their original development failure.

This complements new-scene acquisition: the proposal must repair the failure
it purported to explain. Shared controls are not independent observations.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read,write_new,seal,verify_seal,sha
from repro.program_learning.protocol import runtime_identity
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.diagnosis import candidate_program
from repro.paired.suite import suite_lock
from run_program_learning_diagnosis_pilot import rollout


def prepare(pilot,out):
    m=verify_seal(read(pilot/'manifest.json'))
    out.mkdir(parents=True,exist_ok=False);cases=[];skipped=[]
    for c in m['cases']:
        pd=pilot/'proposals'/c['id'];result=read(pd/'result.json')
        if result['status']!='valid_proposal':
            skipped.append({'id':c['id'],'status':result['status'],'result_sha256':sha(pd/'result.json')});continue
        parent=read(pilot/c['input']/'parent.json');submission=read(pd/'submission.json')
        reference=ROOT/c['training_trace']/'result.json';ref=read(reference)
        if sha(reference)!=c['training_result_sha256'] or ref['success']:
            raise ValueError('original failure evidence differs')
        programs={'original':parent}
        programs.update({name:candidate_program(parent,candidate,{
            'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')})
            for name,candidate in submission['candidates'].items()})
        inputs={}
        for name,program in programs.items():
            path=out/'programs'/c['id']/(name+'.json');write_new(path,program)
            inputs[name]={'path':path.relative_to(out).as_posix(),'sha256':sha(path)}
        cases.append({'id':c['id'],'task':c['task'],'source':c['source'],'seeds':[ref['seed']],
            'reference_path':reference.relative_to(ROOT).as_posix(),'reference_sha256':sha(reference),
            'programs':inputs})
    result=seal({'schema':'program-learning-failure-validation-v1','stage':'development_failure_confirmation',
        'pilot_manifest_path':(pilot/'manifest.json').relative_to(ROOT).as_posix(),'pilot_manifest_sha256':m['sha256'],
        'cases':cases,'skipped_invalid_proposals':skipped,'new_model_calls':0,'max_rollouts':3*len(cases),
        'watchdog_s':150,'implementation':{'runtime':runtime_identity(),'validation_files':{
            str(Path(__file__).resolve().relative_to(ROOT)).replace('\\','/'):sha(__file__),
            'scripts/run_program_learning_diagnosis_pilot.py':sha(ROOT/'scripts/run_program_learning_diagnosis_pilot.py')}},
        'notes':['All accepted interventions are tested; none selected by these results before registration.',
            'Original failing scenes were visible to Astra. This is development validation, not transfer.',
            'One fresh original execution is shared by both interventions per scene: correlated comparisons.',
            'Do not treat replays of the same deterministic initial scene as independent attribution evidence.',
            'Proposal costs are shared with the earlier pilot and referenced, not zero-cost generation.',
            'Both successful repairs and regressions are retained for subsequent operator learning.']})
    write_new(out/'manifest.json',result)
    print(json.dumps({'prepared':len(cases),'new_rollouts':result['max_rollouts'],'sha256':result['sha256']}))


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    need_path=(out/'manifest.json').relative_to(ROOT).as_posix()
    if json.loads(subprocess.check_output(['git','show','origin/main:'+need_path],cwd=ROOT))!=m:
        raise ValueError('publish validation manifest before executing')
    for p,h in m['implementation']['validation_files'].items():
        if sha(ROOT/p)!=h:raise ValueError('validation implementation drift')
    if m['implementation']['runtime']!=runtime_identity():raise ValueError('native runtime drift')
    ledger=BudgetLedger(out/'budget',{'model_call':0,'rollout':m['max_rollouts']},owner='failure_validation',create=True)
    rows=[]
    with suite_lock(out):
        for c in m['cases']:
            results={};receipts={}
            for variant in ('original','e0','e1'):
                item=c['programs'][variant]
                if sha(out/item['path'])!=item['sha256']:raise ValueError('frozen program changed')
                results[variant],receipts[variant]=rollout(out,m,c,'validation',0,variant,read(out/item['path']),ledger)
            baseline=results['original'];reference=read(ROOT/c['reference_path'])
            if sha(ROOT/c['reference_path'])!=c['reference_sha256']:raise ValueError('failure reference changed')
            fields=('initial_scene_sha256','initial_observation_sha256','initial_images',
                    'trajectory_seed','trajectory_sha256','scenario_sha256')
            if receipts['original']['valid_execution']:
                if baseline['success'] or any(baseline[f]!=reference[f] for f in fields):
                    raise ValueError('original failure did not reproduce')
                for filename in ('actions.json','final_state.json'):
                    previous=ROOT/c['reference_path'];previous=previous.parent/filename
                    current=out/'validation'/c['id']/'pair0-original'/filename
                    if read(previous)!=read(current):raise ValueError('original trajectory changed')
            for variant in ('e0','e1'):
                intervention=results[variant]
                valid=receipts['original']['valid_execution'] and receipts[variant]['valid_execution']
                if valid and any(baseline[f]!=intervention[f] for f in fields):
                    raise ValueError('validation initial states differ')
                rows.append({'case':c['id'],'task':c['task'],'intervention':variant,
                    'valid_pair':bool(valid),'original_success':baseline.get('success') if baseline else None,
                    'intervention_success':intervention.get('success') if intervention else None,
                    'original_receipt':receipts['original'],'intervention_receipt':receipts[variant],
                    'eligible_patch_example':bool(valid and not baseline['success'] and intervention['success'])})
    report={'schema':'program-learning-failure-validation-results-v1','manifest_sha256':m['sha256'],
        'rows':rows,'budget':ledger.summary(),'status':'development_validation_finished',
        'notes':m['notes']}
    write_new(out/'results.json',report)
    print(json.dumps({'finished':True,'comparisons':len(rows),'verified_repairs':sum(x['eligible_patch_example'] for x in rows)}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pilot',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--run',action='store_true');args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    if args.run:dispatch(out)
    else:prepare(args.pilot.resolve(),out)


if __name__=='__main__':main()
