"""Audit the 24 native references retained after the v1 log-parser stop."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search import execution_audit
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_joint_state import study
from scripts import run_recovery_joint_state as runner
from scripts.run_recovery_refresh_probe_preflight import parity


def audit(out):
    m = runner.verify(out)
    if any((out/p).exists() for p in ('results.json','probe-plan.json')):
        raise ValueError('expected interruption before allocation')
    with suite_lock(out), patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, runner.implementation())
        budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
        if budget['consumed'] != {'rollout':24,'model_call':0} or budget['unsettled']:
            raise ValueError('exactly 24 settled reference attempts required')
        if {r['path'].split('/')[0] for r in execution['episode_rows']} != {'plain','references'}:
            raise ValueError('unexpected intervention execution')
        parents={i:read(out/'parents'/f'{i}.json') for i in range(3)}
        base=read(out/'base.json')
        coverage=set()
        for arm in ('plain','references'):
            rows=read(out/'matrices'/f'{arm}.json')
            if set(rows)!={c['id'] for c in m['cases']}:raise ValueError('reference coverage differs')
            apps={i:study.reference_app(p,base,m['ref'],arm) for i,p in parents.items()}
            for i,app in apps.items():
                if digest(json.loads(json.dumps(app)))!=digest(read(out/'prepared'/arm/f'{i}.json')):
                    raise ValueError('reference compilation differs')
            for c in m['cases']:
                d=out/arm/c['id']; row=rows[c['id']]
                job=read(d.parent/(c['id']+'-job.json'))
                if (job['program']!=apps[c['program']]['program'] or job['policy'] is not None
                        or job['case']['seed']!=c['seed'] or job['scenario_parameters']!=c['parameters']
                        or row['result']!=read(d/'result.json') or row['receipt']!=read(d/'receipt.json')
                        or row['valid']!=row['receipt']['valid']):raise ValueError('reference request differs')
                coverage.add(arm+'/'+c['id'])
        if coverage!={r['path'] for r in execution['episode_rows']} or len(coverage)!=24:
            raise ValueError('unaccounted native execution')
        checks={c['id']:parity(out/'plain'/c['id'],out/'references'/c['id']) for c in m['cases']}
        if checks!=read(out/'reference-parity.json'):raise ValueError('reference parity disposition changed')
        omitted=[]; parse_errors=[]
        for c in m['cases']:
            p=out/'references'/c['id']/'native_runtime/messages.json'
            for i,message in enumerate(read(p)):
                if message.get('role')!='tool':continue
                stdout=json.loads(message['content']).get('stdout','')
                if ' chars omitted] ...' in stdout:
                    omitted.append({'case':c['id'],'message':i,'stdout_chars':len(stdout),'messages_sha256':sha(p)})
                for line in stdout.splitlines():
                    if not line.startswith(('JOINT_STATE_SITE ','MEMORY_PATCH_EVENT ')):continue
                    try:json.loads(line.split(' ',1)[1])
                    except json.JSONDecodeError as e:
                        parse_errors.append({'case':c['id'],'message':i,'prefix':line.split(' ',1)[0],
                                             'line_sha256':digest(line),'error':str(e)})
        if not omitted or not parse_errors:raise ValueError('recorded parser failure not reproduced')
        snapshot={p.relative_to(ROOT).as_posix():sha(p) for p in out.rglob('*') if p.is_file() and p.name!='.suite.lock'}
    return seal({'schema':'joint-state-interruption-audit-v1','audit_valid':True,
        'complete_native_references_valid':execution['invalid_executions']==0,
        'reference_parity':checks,'reference_parity_passed':all(checks.values()),
        'experiment_complete':False,'factorial_interventions_executed':0,
        'failure':'Native Python stdout trimming omitted part of structured logs; selection raised JSONDecodeError before probe-plan publication.',
        'omitted_stdout':omitted,'malformed_events':parse_errors,
        'manifest_sha256':m['sha256'],'auditor_sha256':sha(__file__), 'snapshot':snapshot,
        'costs':{'native_attempts':24,'physical_steps':sum(r['steps'] for r in execution['episode_rows']),
                 'public_queries':sum(r['queries'] for r in execution['episode_rows']),'model_calls':0},
        'disposition':'Retain all 24 costs/evidence. No same-ledger restart or fabricated missing events. A separately frozen logging revision is required.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();report=audit(args.root.resolve());write_new(args.out,report)
    print(json.dumps({k:report[k] for k in ('complete_native_references_valid','reference_parity_passed','factorial_interventions_executed','costs','omitted_stdout')}))


if __name__=='__main__':main()
