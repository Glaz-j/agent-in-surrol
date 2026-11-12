"""Freeze or execute the 40-case full-Python parity check, with no model calls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read, write_new, sha, seal, original_program
from repro.program_learning.protocol import BASELINE, runtime_identity, validate_manifest
from repro.paired.suite import TASKS, suite_lock
from repro.paired.process_watchdog import run_process


def prepare(out):
    baseline = read(ROOT/BASELINE)
    if not baseline['complete'] or baseline['unique_normal_episodes']!=1600:
        raise ValueError('complete audited baseline required')
    lookup = {(r['source'],r['task']):r for r in baseline['episodes']
              if r['policy']=='p0' and r['seed']==1000 and r['condition']=='clean'}
    out.mkdir(exist_ok=False, parents=True)
    cases = []
    for source in (0,1,2):
        for task in TASKS:
            program = original_program(source, task)
            path = out/'programs'/f'{task}_r{source}.json'
            write_new(path, program)
            reference = lookup[(source,task)]
            if sha(ROOT/reference['result_path']) != reference['result_sha256']:
                raise ValueError('baseline result changed')
            for repeat in (0,1) if source==0 else (0,):
                cases.append({'id':f'{task}_r{source}_repeat{repeat}',
                    'task':task, 'source':source, 'replicate':repeat,
                    'seed':1000, 'condition':'clean',
                    'program_path':path.relative_to(ROOT).as_posix(),
                    'program_file_sha256':sha(path),
                    'baseline_result_path':reference['result_path'],
                    'baseline_result_sha256':reference['result_sha256']})
    manifest = seal({'schema':'program-learning-preflight-v1','stage':'parity_only',
        'tasks':list(TASKS), 'cases':cases, 'workers':4, 'watchdog_s':150,
        'model_calls':0, 'baseline_sha256':sha(ROOT/BASELINE),
        'implementation':runtime_identity(),
        'notes':['Known scene 1000: execution parity only, never method evaluation.',
                 'All interventions in later studies reexecute Python and pay full rollout costs.',
                 'This stage does not implement or validate any of the three learning algorithms.']})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared':len(cases),'sha256':manifest['sha256']}))


def dispatch(out):
    m = validate_manifest(out/'manifest.json')
    relative = (out/'manifest.json').relative_to(ROOT).as_posix()
    published = json.loads(subprocess.check_output(['git','show','origin/main:'+relative],cwd=ROOT))
    if published != m:
        raise ValueError('publish the frozen manifest before dispatch')
    stop = threading.Event()
    def lane(cases):
        for case in cases:
            if stop.is_set():
                return
            dest=out/case['id']
            if dest.exists():
                receipt = read(dest/'process.json') if (dest/'process.json').exists() else None
                result = read(dest/'result.json') if (dest/'result.json').exists() else None
                if not receipt or not result or receipt['exit_code'] or receipt['timed_out'] or result['error'] or result['status']!='completed':
                    stop.set()
                    raise RuntimeError('existing attempt needs live/terminal classification; no retry')
                continue
            try:
                process=run_process([sys.executable,'-m','repro.program_learning.episode',
                    '--manifest',str(out/'manifest.json'),'--case',case['id']],
                    ROOT,dest/'process.log',m['watchdog_s'])
                write_new(dest/'process.json',process)
                result=read(dest/'result.json') if (dest/'result.json').exists() else {}
                print(json.dumps({'id':case['id'],'process':process,
                    **{k:result.get(k) for k in ('success','status','env_steps','error')}}),flush=True)
                if process['exit_code'] or process['timed_out'] or result.get('status')!='completed' or result.get('error'):
                    raise RuntimeError('execution fault retained; dispatch stopped')
            except BaseException:
                stop.set()
                raise
    with suite_lock(out), ThreadPoolExecutor(max_workers=m['workers']) as pool:
        jobs=[pool.submit(lane,m['cases'][i::m['workers']]) for i in range(m['workers'])]
        for job in jobs:
            job.result()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--run',action='store_true')
    args=p.parse_args()
    out=args.out.resolve()
    if not out.is_relative_to(ROOT):
        raise ValueError('preflight output must be in repository')
    dispatch(out) if args.run else prepare(out)


if __name__=='__main__':
    main()
