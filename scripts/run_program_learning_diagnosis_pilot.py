"""Small real Astra/physics experiment for active versus random diagnosis.

This is a mechanism pilot, not the full A/B/stack/joint study or transfer result.
All proposal inputs and code identities are frozen before any model call.
"""
import argparse
import json
from pathlib import Path
import random
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read,write_new,seal,verify_seal,sha,digest,validate_program
from repro.program_learning.protocol import runtime_identity
from repro.program_learning.analysis import analyze
from repro.program_learning.active import ActiveDiagnosis
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose,request_bytes
from repro.program_learning.diagnosis import DIAGNOSIS_TOOL,validate_submission,candidate_program
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock

PREFLIGHT=ROOT/'runs/program-learning-preflight-v1-20261112'
AUDIT=ROOT/'results/program-learning-preflight-v1-20261112/final-audit.json'
CASES=(('NeedlePick',1),('PegTransfer',0),('BiPegTransfer',2))
SYSTEM='''Design controlled code interventions for the supplied robot program and its failed execution.
Submit exactly h0 and h1 competing physical/program-dependency explanations plus an explicit other hypothesis.
Submit exactly e0 and e1, each a COMPLETE executable replacement Python program, not a code fragment.
Each intervention should isolate a different proposed cause while retaining unrelated program behavior.
The unchanged native evaluator and native step horizon determine success. Never infer success from finish text.
Use only the documented public robo API and allowed numerical Python. Do not access task identity, seed,
filesystem, private fields, simulator internals or resets. Derive geometry from live state, not trace constants.
No classes, generators, recursive helpers, dynamic attribute access, or try/finally. Ordinary loops and
nonrecursive helpers are supported. A separate conservative static checker accepts/rejects the whole proposal.
Each program must work from episode start with fresh local variables; the original prefix is not preexecuted.
For each experiment predict a distribution over paired outcomes 00,01,10,11 for EACH hypothesis.
First digit is original program native success, second digit is intervention native success on the SAME new
initial scene. Probabilities sum to 1 and every outcome has at least .01 support. Predictions are subjective,
not calibrated facts. expected_cost is expected TOTAL simulation steps of BOTH complete executions, positive
and no larger than twice the native horizon. Explain precisely which dependency each intervention changes.
Use the failure to distinguish plausible causes; do not invent evidence or hardcode task-specific scene values.
'''


def implementation():
    paths=sorted((ROOT/'repro/program_learning').glob('*.py'))+[Path(__file__).resolve()]
    return {'runtime':runtime_identity(),'pilot_files':{p.relative_to(ROOT).as_posix():sha(p) for p in paths},
        'proposal_dependencies':{p:sha(ROOT/p) for p in ('repro/repair/generation.py','repro/repair/candidate.py')}}


def prepare(out):
    audit=read(AUDIT)
    if not audit['complete_valid'] or audit['audited']!=40:raise ValueError('parity audit incomplete')
    out.mkdir(parents=True,exist_ok=False)
    cases=[]
    for index,(task,source) in enumerate(CASES):
        trace=PREFLIGHT/f'{task}_r{source}_repeat0'
        result=read(trace/'result.json');parent=read(trace/'program.json')
        row=next(x for x in audit['episodes'] if x['id']==trace.name)
        if sha(trace/'result.json')!=row['result_sha256'] or result['success'] or result['error']:
            raise ValueError('selected input is not a verified failed execution')
        for rel,hash_value in result['evidence_sha256'].items():
            if sha(trace/rel)!=hash_value:raise ValueError('input evidence changed')
        validate_program(parent,verify_native=True)
        # Only actual native tool-visible outputs, never recorder before/after states.
        messages=read(trace/'native_runtime/messages.json')
        feedback=[{'role':'tool','content':x['content']} for x in messages if x.get('role')=='tool']
        api='\n'.join(line for line in (trace/'prompt.txt').read_text(encoding='utf-8').splitlines()
                      if not line.startswith('- seed:'))
        view={'native_interface_and_task':api,'program_responses':parent['responses'],
            'observed_tool_outputs':feedback,'native_success':False,
            'dependency_analysis':analyze(parent['responses'])}
        case_dir=out/f'input-{index}'
        write_new(case_dir/'parent.json',parent);write_new(case_dir/'learner-view.json',view)
        request=request_bytes([{'role':'system','content':SYSTEM},
            {'role':'user','content':json.dumps(view,ensure_ascii=False)}],DIAGNOSIS_TOOL)
        if len(request)>128000:raise ValueError('request exceeds frozen byte cap')
        (case_dir/'request.json').write_bytes(request)
        rng=random.Random(421+index)
        cases.append({'id':f'case{index}','task':task,'source':source,'input':case_dir.relative_to(out).as_posix(),
            'parent_sha256':parent['sha256'],'input_hashes':{p.name:sha(p) for p in sorted(case_dir.iterdir())},
            'training_trace':trace.relative_to(ROOT).as_posix(),'training_result_sha256':sha(trace/'result.json'),
            'seeds':[1001,1002],'random_schedule':[rng.choice(['e0','e1']) for _ in range(2)]})
    m=seal({'schema':'program-learning-diagnosis-pilot-v1','stage':'development_mechanism_pilot',
        'cases':cases,'arms':['active','random'],'model_calls':3,'rollouts_per_arm':12,
        'pairs_per_case':2,'watchdog_s':150,'model_timeout_s':300,
        'implementation':implementation(),'parity_audit_sha256':sha(AUDIT),
        'stopping':{'min_pairs':2,'posterior_threshold':.95},
        'notes':['Shared identical Astra proposals: comparison isolates acquisition, not complete research methods.',
            'Three selected historical failures; scenes 1001/1002 are development, not held-out evaluation.',
            'Predictions are uncalibrated model judgments with other hypothesis; posterior is conditional.',
            'Each pair pays two fresh full executions; same-scene duplicates are not independent evidence.',
            'All invalid proposals and execution faults retained; no regeneration or rerun.',
            'Operator evolution, transfer and all three full A/B/stack/joint studies remain required.']})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':len(cases),'manifest_sha256':m['sha256'],'max_new_rollouts':24}),flush=True)


def manifest(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['schema']!='program-learning-diagnosis-pilot-v1' or m['implementation']!=implementation():
        raise ValueError('pilot schema/code drift')
    for c in m['cases']:
        for name,expected in c['input_hashes'].items():
            if sha(out/c['input']/name)!=expected:raise ValueError('frozen input drift')
    return m


def rollout(out,m,c,arm,pair,variant,program,ledger):
    dest=out/arm/c['id']/f'pair{pair}-{variant}'
    case={'id':dest.relative_to(out).as_posix(),'seed':c['seeds'][pair],'condition':'clean'}
    claim=ledger.claim('rollout',digest({'program':program['sha256'],'case':case}))
    job=dest.parent/(dest.name+'-job.json')
    write_new(job,{'program':program,'case':case,'implementation':m['implementation']['runtime'],
                   'manifest_sha256':m['sha256'],'claim':claim,'out':dest.relative_to(ROOT).as_posix()})
    process=run_process([sys.executable,str(Path(__file__).resolve()),'--episode-job',str(job)],
                        ROOT,dest/'process.log',m['watchdog_s'])
    write_new(dest/'process.json',process)
    result=read(dest/'result.json') if (dest/'result.json').exists() else None
    valid=(not process['exit_code'] and not process['timed_out'] and result
           and result['status']=='completed' and result['error'] is None)
    receipt={'job_sha256':sha(job),'process_sha256':sha(dest/'process.json'),
        'result_sha256':sha(dest/'result.json') if result else None,'valid_execution':bool(valid)}
    write_new(dest/'receipt.json',receipt)
    ledger.settle(claim,status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
        evidence_sha256=sha(dest/'receipt.json'),costs={
            'env_steps':result.get('env_steps') if result else None,
            'public_state_queries':result.get('public_state_queries') if result else None,
            'wall_s':result.get('total_wall_s') if result else None})
    print(json.dumps({'case':c['id'],'arm':arm,'pair':pair,'variant':variant,'valid':bool(valid),
        'success':result.get('success') if result else None,'steps':result.get('env_steps') if result else None}),flush=True)
    return result,receipt


def dispatch(out):
    m=manifest(out)
    published=json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))
    if published!=m:raise ValueError('publish manifest before model calls')
    ledger=BudgetLedger(out/'shared-proposal-budget',{'model_call':m['model_calls'],'rollout':0},owner='shared_proposals',create=True)
    arm_ledgers={a:BudgetLedger(out/(a+'-budget'),{'model_call':0,'rollout':m['rollouts_per_arm']},owner=a,create=True) for a in m['arms']}
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    rows=[]
    with suite_lock(out):
        for c in m['cases']:
            parent=read(out/c['input']/'parent.json');proposal_dir=out/'proposals'/c['id']
            r=propose((out/c['input']/'request.json').read_bytes(),DIAGNOSIS_TOOL,proposal_dir,ledger,
                lambda value:validate_submission(value,parent),api_key=key,timeout_s=m['model_timeout_s'])
            print(json.dumps({'case':c['id'],'proposal_status':r['status'],'tokens':r['tokens']}),flush=True)
            if r['status']!='valid_proposal':
                rows.append({'case':c['id'],'status':r['status']});continue
            submission=read(proposal_dir/'submission.json')
            candidates={name:candidate_program(parent,candidate,{
                'path':(proposal_dir/'submission.json').relative_to(ROOT).as_posix(),
                'sha256':sha(proposal_dir/'submission.json')}) for name,candidate in submission['candidates'].items()}
            for arm in m['arms']:
                diagnosis=ActiveDiagnosis(submission['prediction_model']);remaining=4*parent['max_episode_steps']
                for pair in range(m['pairs_per_case']):
                    decision=diagnosis.choose(remaining)
                    selected=decision['selected']['experiment'] if decision['selected'] else None
                    if arm=='random':selected=c['random_schedule'][pair]
                    decision.update(actual_selected=selected,arm=arm,remaining_simulation_step_cap=remaining)
                    write_new(out/arm/c['id']/f'decision-{pair}.json',decision)
                    if selected is None:break
                    p0,receipt0=rollout(out,m,c,arm,pair,'original',parent,arm_ledgers[arm])
                    p1,receipt1=rollout(out,m,c,arm,pair,'intervention',candidates[selected],arm_ledgers[arm])
                    evidence={'original':receipt0,'intervention':receipt1,'selected':selected,'decision_sha256':sha(out/arm/c['id']/f'decision-{pair}.json')}
                    write_new(out/arm/c['id']/f'pair-{pair}.json',evidence)
                    if not receipt0['valid_execution'] or not receipt1['valid_execution']:
                        rows.append({'case':c['id'],'arm':arm,'pair':pair,'status':'execution_fault'});break
                    for field in ('initial_scene_sha256','initial_observation_sha256','initial_images',
                                  'trajectory_seed','trajectory_sha256','scenario_sha256'):
                        if field not in p0 or field not in p1 or p0[field]!=p1[field]:
                            raise ValueError('paired initial state differs or evidence missing')
                    remaining-=p0['env_steps']+p1['env_steps']
                    outcome=str(int(p0['success']))+str(int(p1['success']))
                    update=diagnosis.observe(selected,outcome,pair_cluster=f"{c['id']}-scene{pair}",
                        attempt_ids=[p0['id'],p1['id']],evidence_sha256=digest(evidence))
                    write_new(out/arm/c['id']/f'posterior-{pair}.json',update)
                    rows.append({'case':c['id'],'arm':arm,'pair':pair,'selected':selected,'outcome':outcome,
                        'steps':p0['env_steps']+p1['env_steps'],'posterior':diagnosis.posterior,
                        'stopping':diagnosis.stopping(**m['stopping'])})
                    if diagnosis.stopping(**m['stopping'])['stop']:break
    report={'schema':'program-learning-diagnosis-pilot-results-v1','manifest_sha256':m['sha256'],
        'rows':rows,'shared_model_cost':ledger.summary(),'arm_costs':{a:l.summary() for a,l in arm_ledgers.items()},
        'status':'pilot_finished_not_full_study','notes':m['notes']}
    write_new(out/'pilot-results.json',report)
    print(json.dumps({'pilot_finished':True,'rows':len(rows)}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path);p.add_argument('--run',action='store_true')
    p.add_argument('--episode-job',type=Path);args=p.parse_args()
    if args.episode_job:
        from repro.program_learning.episode import execute
        job=read(args.episode_job)
        if job['implementation']!=runtime_identity():raise ValueError('runtime changed')
        r=execute(job['program'],job['case'],ROOT/job['out'],job['implementation'])
        return 0 if r['status']=='completed' and r['error'] is None else 2
    out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)
    return 0


if __name__=='__main__':raise SystemExit(main())
