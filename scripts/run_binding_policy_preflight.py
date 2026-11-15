"""Freeze/run/audit the executable canonical binding-policy interface."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.budget import BudgetLedger
from repro.recovery_binding_learning.compiler import application,FIXED
from repro.recovery_binding_learning.context import features
from repro.recovery_binding_learning.proposal import evaluate
from repro.recovery_joint_state.compact import logged
from repro.recovery_joint_state.study import summarize
from repro.recovery_search import execution_audit
from repro.recovery_disturbance.scenarios import specification
from scripts import run_recovery_online_binding as previous
from scripts.run_recovery_refresh_probe_preflight import parity
from scripts.report_recovery_rebinding_controls import effect
from scripts.run_recovery_fixed_pool import published

SOURCE=ROOT/'runs/recovery-online-binding-v1-20261116'
PROOF=ROOT/'results/recovery-online-binding-v1-20261116/final-audit.json'
PROTOCOL=ROOT/'docs/recovery-binding-policy-interface-v1.md'


def implementation():
    files=[Path(__file__),*[ROOT/'repro/recovery_binding_learning'/name for name in
           ('__init__.py','context.py','proposal.py','compiler.py')]]
    return {'online':previous.implementation(),
            'binding_policy':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    prior=previous.verify(SOURCE)
    proof=verify_seal(read(PROOF))
    if not (proof['complete_valid'] and proof['online_validation_passed']
            and proof['manifest_sha256']==prior['sha256'] and proof['terminal_sha256']==sha(SOURCE/'results.json')
            and proof['auditor_sha256']==sha(ROOT/'scripts/run_recovery_online_binding.py')):
        raise ValueError('complete online baseline audit required')
    published(PROOF.parent,PROOF.name)
    cases=[c for c in prior['cases'] if c['seed']==1802]
    if len(cases)!=6:raise ValueError('six exposed cases required')
    parents={i:read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    base=read(SOURCE/'base.json');ref={'path':PROTOCOL.relative_to(ROOT).as_posix(),'sha256':sha(PROTOCOL)}
    apps={arm:{i:application(p,base,ref,body) for i,p in parents.items()} for arm,body in FIXED.items()}
    out.mkdir(parents=True,exist_ok=False)
    write_new(out/'base.json',base)
    for i,p in parents.items():write_new(out/'parents'/f'{i}.json',p)
    for arm,group in apps.items():
        for i,app in group.items():write_new(out/'prepared'/arm/f'{i}.json',app)
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}
    external=[PROOF,PROTOCOL,SOURCE/'manifest.json',SOURCE/'results.json',
              SOURCE/'matrices/none.json',SOURCE/'matrices/partial.json']
    write_new(out/'manifest.json',seal({'schema':'binding-policy-native-preflight-v1',
        'implementation':implementation(),'inputs':inputs,'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'cases':cases,'arms':list(FIXED),'ref':ref,'limits':{'rollout':18,'model_call':0},
        'budget_owner':'binding_policy_preflight_v1','watchdog_s':180,'model_timeout_s':75,
        'scope':'Fixed-body interface parity and coordinate-write validation; no learned or source-transfer claim.'}))


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation() or m['arms']!=list(FIXED) or m['limits']!={'rollout':18,'model_call':0}:
        raise ValueError('frozen implementation or arms differ')
    for root,files in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p)!=h:raise ValueError('frozen input differs')
    if reconstruct:
        for arm,body in FIXED.items():
            for i in range(3):
                app=application(read(out/'parents'/f'{i}.json'),read(out/'base.json'),m['ref'],body)
                if digest(app)!=digest(read(out/'prepared'/arm/f'{i}.json')):raise ValueError('source reconstruction differs')
    return m


def run(out):
    # Reuse only the unchanged native execution loop with this study's verifier
    # and arm list; no frozen previous source or global on-disk file is changed.
    with patch.object(previous,'verify',verify),patch.object(previous,'ARMS',tuple(FIXED)):
        previous.run(out)


def decisions(directory,app):
    events=logged(directory,'BINDING_POLICY_SITE');snapshots=logged(directory,'MEMORY_PATCH_EVENT')
    blocks=app['binding_policy']['blocks'];body=app['binding_policy']['body'];horizon=app['program']['max_episode_steps']
    if not events or len(events)!=len(snapshots):raise ValueError('decision/snapshot coverage differs')
    if [e['statement'] for e in events]!=[b['statement'] for b in blocks[:len(events)]] or len(events)>len(blocks):
        raise ValueError('source event order differs')
    scale=read(directory/'public_trace.json')[0]['returned']['state']['world_scale']
    used=0;result=[]
    for event,snap,block in zip(events,snapshots,blocks):
        if event['statement']!=snap['statement'] or event['used_before']!=used:
            raise ValueError('source decision state differs')
        spec=block['context']
        value=features(spec,snap['before'],snap['fresh'],step=event['step'],horizon=horizon,scale=scale,used=used)
        operations=evaluate(body,value)
        mapping=dict(zip(spec['private_roots'],operations));selected=sorted(n for n,op in mapping.items() if op!='keep')
        if operations!=event['operations'] or event['trigger'] is not bool(selected) or snap['selected_roots']!=selected:
            raise ValueError('policy operations differ')
        if set(snap['after'])!=set(mapping):raise ValueError('after binding coverage differs')
        for name,op in mapping.items():
            expected=snap['before'][name]
            if op=='refresh':expected=snap['fresh'][name]
            elif op in ('refresh_xy','refresh_z'):
                expected=list(expected)
                for axis in ((0,1) if op=='refresh_xy' else (2,)):expected[axis]=snap['fresh'][name][axis]
            if snap['after'][name]!=expected:raise ValueError('committed source value differs')
        result.append({'statement':event['statement'],'step':event['step'],'operations':operations,
                       'input_sha256':digest(value),'trigger':bool(selected)})
        used+=int(bool(selected))
    return result


def audit(out,destination):
    m=verify(out,True);terminal=read(out/'results.json')
    if terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']:raise ValueError('terminal differs')
    with patch.object(execution_audit,'specification',specification):
        execution=execution_audit.audit(out,implementation())
    budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
    if budget!=terminal['budget'] or budget['unsettled'] or budget['consumed']!=m['limits']:
        raise ValueError('complete native accounting required')
    records=[];covered=set();matrices={}
    for arm in FIXED:
        path=out/'matrices'/f'{arm}.json'
        if sha(path)!=terminal['matrices'][arm]:raise ValueError('matrix changed')
        rows=read(path)
        if set(rows)!={c['id'] for c in m['cases']}:raise ValueError('case coverage differs')
        matrices[arm]=rows
        for c in m['cases']:
            cid=c['id'];directory=out/arm/cid;row=rows[cid]
            app=read(out/'prepared'/arm/f"{c['program']}.json")
            job=read(directory.parent/(cid+'-job.json'));r=read(directory/'result.json')
            expected_case={'id':arm+'/'+cid,'seed':c['seed'],
                'condition':specification(c['parameters'],app['program']['task'],app['program']['max_episode_steps'])['condition']}
            if (job['program']!=app['program'] or job['case']!=expected_case or job['policy'] is not None
                    or job['scenario_parameters']!=c['parameters'] or row['result']!=r
                    or row['receipt']!=read(directory/'receipt.json') or row['valid']!=row['receipt']['valid']):
                raise ValueError('native request/receipt differs')
            reference=SOURCE/(arm if arm in ('none','partial') else 'partial')/cid
            old=read(reference/'result.json')
            for p,h in old['evidence_sha256'].items():
                if sha(reference/p)!=h:raise ValueError('reference raw evidence changed')
            same_initial=all(r[k]==old[k] for k in ('initial_scene_sha256','initial_observation_sha256'))
            replay=decisions(directory,app)
            records.append({'arm':arm,'case':cid,'valid':row['valid'],'success':r['success'],
                'same_initial':same_initial,'reference_parity':parity(directory,reference) if arm in ('none','partial') else None,
                'decisions':replay,'injection':effect(directory,r,c)})
            covered.add(arm+'/'+cid)
    if covered!={r['path'] for r in execution['episode_rows']}:raise ValueError('unaccounted episode')
    complete=execution['invalid_executions']==0
    passed=complete and all(r['same_initial'] and r['reference_parity'] is not False and r['injection']['verified'] for r in records)
    report=seal({'schema':'binding-policy-preflight-audit-v1','audit_valid':True,'complete_valid':complete,
        'preflight_passed':bool(passed),'manifest_sha256':m['sha256'],'terminal_sha256':sha(out/'results.json'),
        'auditor_sha256':sha(__file__),'records':records,'summaries':{arm:summarize(rows) for arm,rows in matrices.items()},
        'costs':{'native_attempts':len(covered),'physical_steps':sum(r['steps'] or 0 for r in execution['episode_rows']),
                 'public_queries':sum(r['queries'] or 0 for r in execution['episode_rows']),'model_calls':0,
                 'invalid_executions':execution['invalid_executions']},'scope':m['scope']})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_valid','preflight_passed','summaries','costs')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    group=p.add_mutually_exclusive_group();group.add_argument('--run',action='store_true');group.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):raise ValueError('repository run required')
    if args.audit:
        dest=args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'):raise ValueError('repository result required')
        audit(out,dest)
    elif args.run:run(out)
    else:prepare(out)


if __name__=='__main__':main()
