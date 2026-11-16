"""Freeze three bounded synthesis treatments after native context qualification."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_runtime_suffix.compiler import application
from repro.recovery_suffix_synthesis.proposal import BRANCHES,TOOL,validate_population
from repro.recovery_suffix_synthesis.feedback import request
from repro.recovery_suffix_synthesis.evidence import dataset,INTERFACE_PROOF
from repro.recovery_joint import model_audit
from scripts import run_runtime_suffix_preflight as interface
from scripts.run_recovery_fixed_pool import published

PROTOCOL=ROOT/'docs/recovery-runtime-suffix-synthesis-v1.md'


def implementation():
    files=[Path(__file__),ROOT/'repro/program_learning/proposals.py',
        ROOT/'repro/recovery_joint/model_audit.py',ROOT/'repro/recovery_grasp_synthesis/proposal.py',
        *sorted((ROOT/'repro/recovery_suffix_synthesis').glob('*.py'))]
    return {'interface':interface.implementation(),
        'synthesis':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    data=dataset(); cases=read(interface.SOURCE/'manifest.json')['cases']
    planned={b:request(data,b) for b in BRANCHES}
    out.mkdir(parents=True,exist_ok=False);write_new(out/'feedback.json',data)
    for pid in sorted({c['program'] for c in cases}):
        write_new(out/'parents'/f'{pid}.json',read(interface.PARENTS/f'{pid}.json'))
    for branch,raw in planned.items():
        p=out/'planned'/branch/'request.json';p.parent.mkdir(parents=True);p.write_bytes(raw)
    external={**data['dependencies'],PROTOCOL.relative_to(ROOT).as_posix():sha(PROTOCOL)}
    write_new(out/'manifest.json',seal({'schema':'runtime-suffix-synthesis-v1',
        'implementation':implementation(),'branches':list(BRANCHES),'cases':cases,
        'inputs':{p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs':external,'proposal_limits':{'rollout':0,'model_call':3},
        'proposal_owner':'runtime_suffix_synthesis_v1','timeout_s':300,
        'native_attempts':0,'planned_primary_screen_slots':288,
        'scope':'Three exploratory generation treatments, two body/predicate pairs each, compiled on all six original sources. No native candidate execution, independent search repetition or learned-method admission.'}))
    print(json.dumps({'prepared':True,'request_bytes':{b:len(raw) for b,raw in planned.items()},
        'model_calls_max':3,'native_attempts':0}),flush=True)


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    if (m['implementation']!=implementation() or m['branches']!=list(BRANCHES)
            or m['cases']!=read(interface.SOURCE/'manifest.json')['cases']
            or m['proposal_limits']!={'rollout':0,'model_call':3}):
        raise ValueError('frozen synthesis implementation/allocation drift')
    for root,table in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for path,expected in table.items():
            if sha(root/path)!=expected:raise ValueError('frozen synthesis input drift')
    if reconstruct:
        data=dataset()
        if data!=read(out/'feedback.json'):raise ValueError('feedback reconstruction differs')
        for b in BRANCHES:
            if request(data,b)!=(out/'planned'/b/'request.json').read_bytes():
                raise ValueError('planned request reconstruction differs')
        for pid in {c['program'] for c in m['cases']}:
            if read(out/'parents'/f'{pid}.json')!=read(interface.PARENTS/f'{pid}.json'):
                raise ValueError('source substitution')
    return m


def compile_all(out,m,branch,value):
    ref_path=out/'proposals'/branch/'submission.json'
    ref={'path':ref_path.relative_to(ROOT).as_posix(),'sha256':sha(ref_path)}
    rows,apps=[],{}
    with registered(interface.baseline.distribution.direct.replay.MAPPING):
        for index,item in enumerate(value['programs']):
            for pid in sorted({c['program'] for c in m['cases']}):
                row={'branch':branch,'candidate_index':index,'candidate_id':item['id'],'program':pid}
                path=f'compiled/{branch}/{index}/{pid}.json'
                try:
                    app=application(read(out/'parents'/f'{pid}.json'),ref,
                        body=item['repair_body'],monitor=item['monitor_expression'],masked=branch=='matched_blind')
                except (ValueError,TypeError,SyntaxError) as exc:
                    row.update(status='compilation_rejected',error_type=type(exc).__name__,reason=str(exc))
                else:
                    apps[path]=app
                    row.update(status='compiled',application_path=path,application_digest=digest(app))
                rows.append(row)
    return rows,apps


def run(out):
    m=verify(out,True);published(out,'manifest.json');published(INTERFACE_PROOF.parent,INTERFACE_PROOF.name)
    credential=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        ledger=BudgetLedger(out/'proposal-budget',m['proposal_limits'],owner=m['proposal_owner'],create=True)
        proposals,compiled={},[]
        for branch in BRANCHES:
            validator=lambda value,b=branch:validate_population(value,b)
            result=propose((out/'planned'/branch/'request.json').read_bytes(),TOOL,out/'proposals'/branch,
                ledger,validator,api_key=credential,timeout_s=m['timeout_s'])
            if result['status']=='valid_proposal':
                rows,apps=compile_all(out,m,branch,read(out/'proposals'/branch/'submission.json'))
                for path,app in apps.items():write_new(out/path,app)
                compiled.extend(rows)
            proposals[branch]={'status':result['status'],'result_sha256':sha(out/'proposals'/branch/'result.json')}
            print(json.dumps({'branch':branch,'status':result['status'],'tokens':result['tokens']}),flush=True)
        write_new(out/'compilations.json',compiled)
        write_new(out/'results.json',{'status':'finished','manifest_sha256':m['sha256'],
            'proposals':proposals,'compilations_sha256':sha(out/'compilations.json'),
            'compiled_files':{p.relative_to(out).as_posix():sha(p) for p in (out/'compiled').rglob('*.json')}
                if (out/'compiled').exists() else {},'budget':ledger.summary()})


def audit(out,destination):
    m=verify(out,True);terminal=read(out/'results.json')
    with patch.object(model_audit,'TOOL',TOOL),patch.object(model_audit,'validate_population',
            lambda value:validate_population(value,'matched_context')):
        proof=model_audit.audit(out,limits=m['proposal_limits'],owner=m['proposal_owner'])
    if (terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']
            or terminal['budget']!=proof['budget'] or proof['budget']['unsettled']
            or proof['budget']['consumed']!=m['proposal_limits'] or proof['model_attempts_verified']!=3
            or terminal['compilations_sha256']!=sha(out/'compilations.json')
            or set(terminal['proposals'])!=set(BRANCHES)):
        raise ValueError('complete three-request accounting required')
    reconstructed,covered,accepted=[],set(),0
    for branch in BRANCHES:
        folder=out/'proposals'/branch;result=read(folder/'result.json')
        if (terminal['proposals'][branch]!={'status':result['status'],'result_sha256':sha(folder/'result.json')}
                or (folder/'request.body.json').read_bytes()!=(out/'planned'/branch/'request.json').read_bytes()):
            raise ValueError('actual request or terminal differs')
        if result['status']=='valid_proposal':
            value=validate_population(read(folder/'submission.json'),branch);accepted+=1
            rows,apps=compile_all(out,m,branch,value);reconstructed.extend(rows)
            for path,app in apps.items():
                if app!=read(out/path) or sha(out/path)!=terminal['compiled_files'][path]:
                    raise ValueError('compiled proposal reconstruction differs')
                covered.add(path)
    if reconstructed!=read(out/'compilations.json') or covered!=set(terminal['compiled_files']):
        raise ValueError('unaccounted compilation')
    report=seal({'schema':'runtime-suffix-synthesis-audit-v1','complete_accounting':True,
        'manifest_sha256':m['sha256'],'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'accepted_requests':accepted,'candidate_programs':accepted*2,'generation_audit':proof,
        'compilations':reconstructed,'compiled':len(covered),'native_attempts':0,
        'inherited_costs':read(out/'feedback.json')['inherited_costs'],
        'raw_inputs':{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope':m['scope'],'learned_method_admitted':False})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_accounting','accepted_requests','candidate_programs','compiled','native_attempts')}),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare',action='store_true');g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    a=p.parse_args();out=a.out.resolve()
    if a.prepare:prepare(out)
    elif a.run:run(out)
    else:audit(out,a.audit.resolve())
