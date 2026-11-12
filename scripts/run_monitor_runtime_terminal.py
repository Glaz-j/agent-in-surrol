"""Revalidate native termination with the same three archived model repairs.

No new HTTP request is allowed. This is a paired implementation correction,
not three additional independent online-model samples.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_continuation.transport import canonical_request
from repro.program_learning.artifacts import read,write_new,sha,digest,seal,verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.process_watchdog import run_process
from repro.paired.suite import suite_lock
from run_monitor_runtime_preflight import implementation as base_implementation,pair_check

SOURCE='runs/monitor-runtime-v2-20261112'


def implementation():
    files=[Path(__file__).resolve(),*sorted((ROOT/'repro/monitor_continuation').glob('*.py'))]
    return {'base':base_implementation(),'correction':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def prepare(out):
    out.mkdir(parents=True,exist_ok=False);prior=ROOT/SOURCE
    audit=ROOT/'results/monitor-runtime-v2-20261112/final-audit.json'
    if not read(audit)['complete_valid']:raise ValueError('source audit missing')
    cases=[]
    for cid,row in read(prior/'matrices/model.json').items():
        path=prior/'model'/(cid+'-job.json');job=read(path);model=prior/'model'/cid/'allocation/models/0'
        cases.append({'id':cid,'source_job':path.relative_to(ROOT).as_posix(),'source_job_sha256':sha(path),
            'source_result':(prior/row['result_path']).relative_to(ROOT).as_posix(),'source_result_sha256':sha(prior/row['result_path']),
            'model_source':model.relative_to(ROOT).as_posix(),
            'model_files':{p:sha(model/p) for p in ('request.body.json','response.body','result.json','submission.json')}})
    m=seal({'schema':'monitor-native-terminal-correction-v1','cases':cases,'limits':{'model_call':0,'rollout':3},
        'implementation':implementation(),'source_audit':{'path':audit.relative_to(ROOT).as_posix(),'sha256':sha(audit)},
        'workers':3,'watchdog_s':150,'budget_owner':'monitor_native_terminal_correction',
        'notes':['Reuse three archived accepted model responses; no new model requests or tokens.',
            'Model request context must match except the native tool payload final elapsed_s field.',
            'Both native terminated and truncated feedback can legally omit a trailing checkpoint.',
            'Remaining source cells and finish are still dispatched through the unchanged native runtime.',
            'Require the same initial state, physical actions, final state and query count as each original model episode.',
            'Retain the original invalid episode and its incurred cost. Do not retroactively relabel it.']})
    write_new(out/'manifest.json',m);print(json.dumps({'prepared':True,'manifest_sha256':m['sha256']}))


def dispatch(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation():raise ValueError('implementation drift')
    if sha(ROOT/m['source_audit']['path'])!=m['source_audit']['sha256']:raise ValueError('source audit drift')
    if json.loads(subprocess.check_output(['git','show','origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()],cwd=ROOT))!=m:
        raise ValueError('publish correction protocol first')
    ledger=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner'],create=True)
    def run(c):
        if sha(ROOT/c['source_job'])!=c['source_job_sha256'] or sha(ROOT/c['source_result'])!=c['source_result_sha256']:raise ValueError('source evidence changed')
        for name,h in c['model_files'].items():
            if sha(ROOT/c['model_source']/name)!=h:raise ValueError('archived model changed')
        source=read(ROOT/c['source_job']);dest=out/c['id'];case={**source['case'],'id':c['id']}
        claim=ledger.claim('rollout',digest({'program':source['program']['sha256'],'case':case,'source_job_sha256':c['source_job_sha256']}))
        job={**source,'case':case,'implementation':m['implementation'],'manifest_sha256':m['sha256'],'claim':claim,
            'out':dest.relative_to(ROOT).as_posix(),'budget_path':(out/'budget').relative_to(ROOT).as_posix(),
            'budget_limits':m['limits'],'budget_owner':m['budget_owner'],'replay_sources':[c['model_source']]}
        path=out/(c['id']+'-job.json');write_new(path,job)
        process=run_process([sys.executable,'-m','repro.monitor_continuation.episode','--job',str(path)],ROOT,dest/'process.log',m['watchdog_s'])
        write_new(dest/'process.json',process);result=read(dest/'result.json') if (dest/'result.json').exists() else None
        valid=runtime_valid(dest,result,process)
        receipt={'job_sha256':sha(path),'process_sha256':sha(dest/'process.json'),'result_sha256':sha(dest/'result.json') if result else None,'valid':valid}
        write_new(dest/'receipt.json',receipt)
        ledger.settle(claim,status=('completed' if result['success'] else 'task_failure') if valid else 'runtime_error',
            evidence_sha256=sha(dest/'receipt.json'),costs={'env_steps':result.get('env_steps') if result else None,
                'public_state_queries':result.get('public_state_queries') if result else None,'wall_s':result.get('total_wall_s') if result else None})
        print(json.dumps({'case':c['id'],'valid':valid,'success':result.get('success') if result else None}),flush=True)
        return c['id'],{'result':result,'receipt':receipt,'valid':valid}
    with suite_lock(out):
        with ThreadPoolExecutor(max_workers=m['workers']) as pool:rows=dict(pool.map(run,m['cases']))
    write_new(out/'results.json',{'schema':'monitor-native-terminal-results-v1','status':'finished',
        'manifest_sha256':m['sha256'],'rows':rows,'budget':ledger.summary()})


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true')
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT):raise ValueError('output outside repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':main()
