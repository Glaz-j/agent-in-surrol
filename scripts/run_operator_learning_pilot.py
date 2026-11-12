"""Two-generation operator search, selected only on development execution.

This component pilot does not replace the complete diagnosis A/B/stack/joint
study. It tests constrained operator induction, mutation, merging and transfer.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.operator_learning.edits import apply_operator
from repro.operator_learning.proposal import TOOL,SYSTEM,validate_population
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal,original_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.protocol import runtime_identity
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes,propose
from repro.paired.suite import suite_lock
from run_program_learning_diagnosis_pilot import rollout

PRIOR=ROOT/'runs/program-learning-diagnosis-pilot-v1-20261112'
VALIDATION=ROOT/'runs/program-learning-failure-validation-v1-20261112'
VALIDATION_AUDIT=ROOT/'results/program-learning-failure-validation-v1-20261112/final-audit.json'
DEV=(('NeedlePick',1),('PegTransfer',0))
TRANSFER=(('NeedleRegrasp',0),('GauzeRetrieve',0),('NeedlePick',2),('PegTransfer',2))


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/operator_learning').glob('*.py'))]
    files += [ROOT/p for p in ('scripts/run_program_learning_diagnosis_pilot.py',
        'repro/program_learning/proposals.py','repro/program_learning/budget.py',
        'repro/program_learning/diagnosis.py','repro/program_learning/analysis.py',
        'repro/repair/candidate.py','repro/repair/generation.py')]
    return {'runtime':runtime_identity(),'operator_learning_files':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def tool_feedback(path):
    messages=read(path/'native_runtime/messages.json')
    # Exactly actual tool outputs, never privileged recorder before/after states.
    return [m['content'] for m in messages if m.get('role')=='tool'][-3:]


def prepare(out):
    va=read(VALIDATION_AUDIT)
    if not va['complete_valid'] or va['verified_repairs']!=3:raise ValueError('verified patch audit required')
    if sha(VALIDATION/'results.json')!=va['results_sha256']:raise ValueError('patch evidence changed')
    out.mkdir(parents=True,exist_ok=False)
    examples=[]
    for index in (0,1):
        case=f'case{index}';before=read(PRIOR/f'input-{index}/parent.json')
        after=read(VALIDATION/f'programs/{case}/e0.json')
        example={'id':f'example{index}','before':[x['code'] for x in python_cells(before['responses'])],
            'after':[x['code'] for x in python_cells(after['responses'])],
            'original_native_success':False,'repaired_native_success':True,
            'original_public_tool_feedback':tool_feedback(VALIDATION/f'validation/{case}/pair0-original'),
            'repaired_public_tool_feedback':tool_feedback(VALIDATION/f'validation/{case}/pair0-e0')}
        examples.append(example)
    interface=read(PRIOR/'input-0/learner-view.json')['native_interface_and_task'].split('# Task card')[0]
    view={'round':0,'api_reference':interface,'verified_examples':examples,
        'objective':'Maximize development native success, avoid regression, then minimize steps + 0.25 * state queries.',
        'restrictions':'Only these two task programs are supplied. Held-out program code/outcomes are unavailable to proposal generation.'}
    write_new(out/'learner-view.json',view)
    raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
    if len(raw)>128000:raise ValueError('initial request exceeds cap')
    (out/'request-round0.json').write_bytes(raw)
    cases=[]
    for split,programs,seeds in (('development',DEV,(1000,1001)),('transfer',TRANSFER,(1010,1011))):
        for index,(task,source) in enumerate(programs):
            program=original_program(source,task)
            path=out/'parents'/f'{split}-{index}.json';write_new(path,program)
            for si,seed in enumerate(seeds):
                cases.append({'id':f'{split}-{index}-{si}','split':split,'task':task,'source':source,
                    'seeds':[seed],'program_path':path.relative_to(out).as_posix(),'program_sha256':sha(path)})
    m=seal({'schema':'operator-learning-pilot-v1','cases':cases,'generations':2,'population_size':3,
        'workers':4,'model_calls':2,'max_rollouts':52,'watchdog_s':150,'model_timeout_s':300,
        'implementation':implementation(),'prior_patch_audit_sha256':sha(VALIDATION_AUDIT),
        'input_sha256':{'learner-view.json':sha(out/'learner-view.json'),'request-round0.json':sha(out/'request-round0.json')},
        'selection_rule':'eligible: complete valid development matrix, >=1 structural match; lexicographic max(successes,-regressions,-steps-0.25*queries,-edit_count), ties lexical operator id; baseline included',
        'feedback_rule':'up to two distinct candidate/case pairs sorted regression, failure, then high step+query cost; only native tool feedback',
        'notes':['Operator learner sees only NeedlePick source 1 and PegTransfer source 0 patch examples.',
            'Transfer contains two learner-held-out task programs and two held-out source programs; scene seeds 1010/1011.',
            'Researcher has prior exposure to SurRoL tasks; learner holdout does not erase researcher exposure.',
            'Initial selected operator and final selected operator share fresh original controls in transfer.',
            'All frozen transfer arms execute even if selection retains the same operator: repeated policies are not independent evidence.',
            'Rule grammar is local call-expression replacement, not all Python transformations.',
            'No match uses the unchanged original program and reports coverage separately.',
            'Invalid applications fail selection; failed model calls and rollout faults consume budgets.',
            'Costs of historical patch discovery are shared inputs and referenced separately.',
            'This is B-component learning/evolution evidence, not completion of the full three-study objective.']})
    write_new(out/'manifest.json',m)
    print(json.dumps({'prepared':True,'max_new_rollouts':52,'manifest_sha256':m['sha256'],'request_bytes':len(raw)}))


def run_matrix(out,m,cases,label,operator,proposal_ref,ledger):
    applications={};jobs=[]
    for c in cases:
        parent=read(out/c['program_path'])
        if sha(out/c['program_path'])!=c['program_sha256']:raise ValueError('parent changed')
        if operator is None:application={'status':'baseline','program':parent,'edits':[]}
        else:
            try:application=apply_operator(parent,operator,proposal_ref)
            except Exception as exc:application={'status':'invalid_application','error_type':type(exc).__name__}
        write_new(out/'applications'/label/(c['id']+'.json'),application)
        applications[c['id']]=application
        if application['status']!='invalid_application':jobs.append(c)
    def job(c):
        result,receipt=rollout(out,m,c,label,0,'program',applications[c['id']]['program'],ledger)
        return c['id'],{'result':result,'receipt':receipt,'result_path':f'{label}/{c["id"]}/pair0-program/result.json',
            'application_status':applications[c['id']]['status'],'edit_count':len(applications[c['id']]['edits'])}
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        completed=dict(pool.map(job,jobs))
    for c in cases:
        if c['id'] not in completed:completed[c['id']]={'result':None,'receipt':None,'application_status':'invalid_application','edit_count':0}
    write_new(out/'matrices'/(label+'.json'),completed)
    return completed


def fitness(matrix,baseline,*,is_baseline=False):
    valid=all(x['receipt'] and x['receipt']['valid_execution'] for x in matrix.values())
    coverage=sum(x['application_status']=='applied' for x in matrix.values())
    successes=sum(bool(x['result'] and x['result']['success']) for x in matrix.values())
    regressions=sum(bool(baseline[k]['result'] and baseline[k]['result']['success'] and
        (not x['result'] or not x['result']['success'])) for k,x in matrix.items())
    cost=sum(x['result']['env_steps']+.25*x['result']['public_state_queries'] for x in matrix.values() if x['result'])
    edits=sum(x['edit_count'] for x in matrix.values())
    return {'eligible':valid and (is_baseline or coverage>0),'coverage':coverage,'successes':successes,
        'regressions':regressions,'step_query_cost':cost,'edit_count':edits,
        'score':[successes,-regressions,-cost,-edits]}


def choose(scores):
    eligible=[k for k,v in scores.items() if v['eligible']]
    if not eligible:raise ValueError('no valid baseline or candidate')
    return sorted(eligible,key=lambda k:(tuple(-x for x in scores[k]['score']),k))[0]


def feedback(out,operators,matrices,scores,baseline):
    ranked=[]
    for oid,matrix in matrices.items():
        for case,row in matrix.items():
            if row['result'] is None:continue
            regression=baseline[case]['result']['success'] and not row['result']['success']
            cost=row['result']['env_steps']+.25*row['result']['public_state_queries']
            ranked.append((0 if regression else 1 if not row['result']['success'] else 2,-cost,oid,case,row))
    selected=[]
    for category,negative_cost,oid,case,row in sorted(ranked,key=lambda x:x[:4])[:2]:
        selected.append({'operator_id':oid,'development_case':case,
            'category':['regression','failure','high_cost_success'][category],
            'original_success':baseline[case]['result']['success'],'candidate_success':row['result']['success'],
            'public_tool_feedback':tool_feedback((out/row['result_path']).parent)})
    return {'round':1,'previous_operators':list(operators.values()),'all_development_scores':scores,
        'counterexamples_or_cost_examples':selected,
        'instruction':'Propose two mutations and one merge. Preserve learned applicability and avoid development regressions. No transfer results are available.'}


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    for p,h in m['input_sha256'].items():
        if sha(out/p)!=h:raise ValueError('frozen input drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish manifest before search')
    ledger=BudgetLedger(out/'budget',{'model_call':m['model_calls'],'rollout':m['max_rollouts']},owner='operator_learning',create=True)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    dev=[c for c in m['cases'] if c['split']=='development'];transfer=[c for c in m['cases'] if c['split']=='transfer']
    all_ops={};matrices={};scores={};proposal_refs={};selections=[];generations=[]
    with suite_lock(out):
        baseline=run_matrix(out,m,dev,'development_baseline',None,None,ledger)
        if not all(x['receipt']['valid_execution'] for x in baseline.values()):raise RuntimeError('baseline fault; terminal evidence retained')
        scores['baseline']=fitness(baseline,baseline,is_baseline=True)
        for generation in range(m['generations']):
            if generation==0:raw=(out/'request-round0.json').read_bytes()
            else:
                if not all_ops:break
                view=feedback(out,all_ops,matrices,scores,baseline)
                view['training_context']=read(out/'learner-view.json')
                write_new(out/'feedback-round1.json',view)
                raw=request_bytes([{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],TOOL)
                if len(raw)>128000:raise ValueError('feedback request exceeds frozen cap')
                (out/'request-round1.json').write_bytes(raw)
            pd=out/'proposals'/f'round{generation}'
            result=propose(raw,TOOL,pd,ledger,lambda v:validate_population(v,parents=list(all_ops),round_index=generation),
                api_key=key,timeout_s=m['model_timeout_s'])
            generations.append({'generation':generation,'status':result['status'],'tokens':result['tokens']})
            print(json.dumps(generations[-1]),flush=True)
            if result['status']=='valid_proposal':
                submitted=read(pd/'submission.json')['operators']
                for op in submitted:
                    oid=op['id'];ref={'path':(pd/'submission.json').relative_to(ROOT).as_posix(),'sha256':sha(pd/'submission.json')}
                    all_ops[oid]=op;proposal_refs[oid]=ref
                    matrix=run_matrix(out,m,dev,'development_'+oid,op,ref,ledger)
                    matrices[oid]=matrix;scores[oid]=fitness(matrix,baseline)
                    print(json.dumps({'operator':oid,'fitness':scores[oid]}),flush=True)
            selection={'generation':generation,'selected':choose(scores),'scores':dict(scores),
                'proposal_result_sha256':sha(pd/'result.json')}
            write_new(out/f'selection-round{generation}.json',selection);selections.append(selection)
        # Freeze both selected arms before any held-out rollout or observation.
        selected={'initial':selections[0]['selected'] if selections else 'baseline',
                  'evolved':selections[-1]['selected'] if selections else 'baseline'}
        write_new(out/'transfer-selection.json',{'selected':selected,'development_scores':scores,
            'transfer_used_for_selection':False})
        transfer_baseline=run_matrix(out,m,transfer,'transfer_baseline',None,None,ledger)
        transfer_scores={}
        for arm,oid in selected.items():
            matrix=run_matrix(out,m,transfer,'transfer_'+arm,all_ops.get(oid),proposal_refs.get(oid),ledger)
            transfer_scores[arm]=fitness(matrix,transfer_baseline,is_baseline=oid=='baseline')
    report={'schema':'operator-learning-pilot-results-v1','manifest_sha256':m['sha256'],
        'generations':generations,'development_scores':scores,'selected':selected,'transfer_scores':transfer_scores,
        'budget':ledger.summary(),'status':'component_pilot_finished','notes':m['notes']}
    write_new(out/'results.json',report)
    print(json.dumps({'finished':True,'selected':selected,'transfer_scores':transfer_scores,
                      'consumed':report['budget']['consumed']}),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
