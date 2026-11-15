"""Generate and audit paired-feedback and no-outcome binding policies."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose,request_bytes
from repro.paired.suite import suite_lock
from repro.recovery_binding_learning.feedback import dataset,model_payload,PROOF as FEEDBACK_PROOF
from repro.recovery_binding_learning.proposal import SYSTEM,TOOL,STRINGS,BUILTINS,validate_population,evaluate
from repro.recovery_binding_learning.compiler import application
from repro.recovery_joint import model_audit
from scripts import run_binding_policy_preflight_v2 as preflight
from scripts.run_recovery_fixed_pool import published

SOURCE=ROOT/'runs/recovery-binding-policy-preflight-v2-20261116'
PROOF=ROOT/'results/recovery-binding-policy-preflight-v2-20261116/final-audit.json'
PROTOCOL=ROOT/'docs/recovery-binding-generation-v1.md'
BRANCHES=('matched','unfed')
PROMPT=SYSTEM+'\nAn empty observation_dependencies list means no stored State root; a direct_field can still come from an inline public state query.\n'+\
    'Allowed builtins (range is excluded): '+', '.join(sorted(set(BUILTINS)-{'range'}))+'.\n'+\
    'Allowed string literals in the code body: '+json.dumps(sorted(STRINGS))+'.\n'+\
    'Use list comprehensions, including inside any/all/sum. Do not use docstrings in the function body; put explanations in rationale.\n'


def implementation():
    files=[Path(__file__),ROOT/'repro/recovery_binding_learning/feedback.py',
           ROOT/'repro/program_learning/proposals.py',ROOT/'repro/recovery_joint/model_audit.py']
    return {'preflight':preflight.implementation(),
            'generation':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    previous=preflight.verify(SOURCE);proof=verify_seal(read(PROOF))
    if not (proof['complete_valid'] and proof['preflight_passed']
            and proof['manifest_sha256']==previous['sha256'] and proof['terminal_sha256']==sha(SOURCE/'results.json')
            and proof['auditor_sha256']==sha(ROOT/'scripts/run_binding_policy_preflight_v2.py')):
        raise ValueError('complete native binding preflight required')
    data=dataset();out.mkdir(parents=True,exist_ok=False)
    write_new(out/'feedback.json',data);write_new(out/'base.json',read(SOURCE/'base.json'))
    for i in range(3):write_new(out/'parents'/f'{i}.json',read(SOURCE/'parents'/f'{i}.json'))
    for branch in BRANCHES:
        request=request_bytes([{'role':'system','content':PROMPT},
            {'role':'user','content':json.dumps(model_payload(data,branch=='matched'),sort_keys=True,ensure_ascii=False,allow_nan=False)}],TOOL)
        path=out/'planned'/branch/'request.json';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(request)
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}
    external=[PROOF,FEEDBACK_PROOF,PROTOCOL,SOURCE/'manifest.json',SOURCE/'results.json']
    write_new(out/'manifest.json',seal({'schema':'binding-policy-generation-v1','implementation':implementation(),
        'inputs':inputs,'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'branches':list(BRANCHES),'proposal_limits':{'rollout':0,'model_call':2},
        'proposal_owner':'binding_policy_generation_v1','timeout_s':300,
        'ref':{'path':PROTOCOL.relative_to(ROOT).as_posix(),'sha256':sha(PROTOCOL)},
        'scope':'Two one-shot proposals, four policies; no native evaluation or source-transfer admission.'}))


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    if (m['implementation']!=implementation() or m['branches']!=list(BRANCHES)
            or m['proposal_limits']!={'rollout':0,'model_call':2}):
        raise ValueError('generation implementation or allocation drift')
    for root,files in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p)!=h:raise ValueError('frozen generation input changed')
    if reconstruct:
        data=dataset()
        if data!=read(out/'feedback.json'):raise ValueError('feedback provenance differs')
        for branch in BRANCHES:
            request=request_bytes([{'role':'system','content':PROMPT},
                {'role':'user','content':json.dumps(model_payload(data,branch=='matched'),sort_keys=True,ensure_ascii=False,allow_nan=False)}],TOOL)
            if request!=(out/'planned'/branch/'request.json').read_bytes():raise ValueError('model request differs')
    return m


def compile_all(out,m,value):
    result={}
    for index,policy in enumerate(value['policies']):
        result[index]={i:application(read(out/'parents'/f'{i}.json'),read(out/'base.json'),m['ref'],policy['policy_body'])
                       for i in range(3)}
    return result


def run(out):
    m=verify(out,True);published(out,'manifest.json');published(PROOF.parent,PROOF.name)
    key=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    examples=read(out/'feedback.json')['inputs'];results={}
    with suite_lock(out):
        ledger=BudgetLedger(out/'proposal-budget',m['proposal_limits'],owner=m['proposal_owner'],create=True)
        for branch in BRANCHES:
            compiled={}
            def validator(value):
                value=validate_population(value,examples)
                compiled.update(compile_all(out,m,value))
                return value
            r=propose((out/'planned'/branch/'request.json').read_bytes(),TOOL,out/'proposals'/branch,
                      ledger,validator,api_key=key,timeout_s=m['timeout_s'])
            if r['status']=='valid_proposal':
                for index,group in compiled.items():
                    for pid,app in group.items():write_new(out/'compiled'/branch/str(index)/f'{pid}.json',app)
            results[branch]={'status':r['status'],'result_sha256':sha(out/'proposals'/branch/'result.json')}
            print(json.dumps({'branch':branch,'status':r['status'],'tokens':r['tokens']}),flush=True)
        write_new(out/'results.json',{'status':'finished','manifest_sha256':m['sha256'],
            'proposals':results,'compiled':{p.relative_to(out).as_posix():sha(p) for p in (out/'compiled').rglob('*.json')}
            if (out/'compiled').exists() else {},'budget':ledger.summary()})


def audit(out,destination):
    m=verify(out,True);terminal=read(out/'results.json');data=read(out/'feedback.json')
    if terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']:raise ValueError('terminal differs')
    with patch.object(model_audit,'TOOL',TOOL),patch.object(model_audit,'validate_population',lambda value:validate_population(value,data['inputs'])):
        proof=model_audit.audit(out,limits=m['proposal_limits'],owner=m['proposal_owner'])
    if proof['budget']!=terminal['budget'] or proof['budget']['unsettled'] or proof['budget']['consumed']!=m['proposal_limits']:
        raise ValueError('complete two-request accounting required')
    covered=set();decisions=[];accepted=0
    for branch in BRANCHES:
        folder=out/'proposals'/branch;r=read(folder/'result.json')
        if terminal['proposals'][branch]!={'status':r['status'],'result_sha256':sha(folder/'result.json')}:
            raise ValueError('proposal terminal differs')
        if (folder/'request.body.json').read_bytes()!=(out/'planned'/branch/'request.json').read_bytes():
            raise ValueError('executed request differs')
        if r['status']=='valid_proposal':
            value=validate_population(read(folder/'submission.json'),data['inputs']);apps=compile_all(out,m,value);accepted+=1
            for index,group in apps.items():
                for pid,app in group.items():
                    path=out/'compiled'/branch/str(index)/f'{pid}.json';rel=path.relative_to(out).as_posix()
                    if digest(app)!=digest(read(path)) or sha(path)!=terminal['compiled'][rel]:raise ValueError('compiled candidate differs')
                    covered.add(rel)
            for index,policy in enumerate(value['policies']):
                operations=[evaluate(policy['policy_body'],x) for x in data['inputs']]
                fixed=[label['branches'][1]['operations'] for label in data['paired_outcomes']]
                decisions.append({'branch':branch,'policy_index':index,'policy_id':policy['id'],
                    'training_input_operations':operations,'same_as_fixed_partial_inputs':sum(a==b for a,b in zip(operations,fixed)),
                    'coordinate_operation_inputs':sum(any(op in ('refresh_xy','refresh_z') for op in ops) for ops in operations)})
    if covered!=set(terminal['compiled']):raise ValueError('unaccounted compiled candidate')
    report=seal({'schema':'binding-policy-generation-audit-v1','audit_valid':True,
        'complete_accounting':True,'all_proposals_valid':accepted==2,'accepted_requests':accepted,
        'candidate_policies':accepted*2,'native_attempts':0,'manifest_sha256':m['sha256'],
        'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'generation_audit':proof,'training_decisions':decisions,
        'source_costs':'Reuse of the 48-run online comparison and 24 native interface/correction attempts; earlier discovery is additional.',
        'scope':m['scope'],'learned_method_admitted':False,'transfer_executed':False})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_accounting','all_proposals_valid','accepted_requests','candidate_policies','native_attempts')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group();g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):raise ValueError('repository run required')
    if args.audit:
        dest=args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'):raise ValueError('repository result required')
        audit(out,dest)
    elif args.run:run(out)
    else:prepare(out)


if __name__=='__main__':main()
