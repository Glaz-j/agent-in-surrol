"""A declared small development pilot, not a replacement for the benchmark."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import repro.code_as_action
from repro.offline.bundle import read, write_new
from repro.offline.identity import digest
from repro.confirmation.protocol import implementation as original_identity
from repro.confirmation.program import configuration as original_configuration
from repro.deployment.suite import SOURCES
from repro.paired.process_watchdog import run_process

ROOT=Path(__file__).resolve().parents[2]
POLICIES=('p0','recover','fusion','contact_slow','effect','effect_fast')
TASKS=('GauzeRetrieve','NeedlePick','PegTransfer')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def implementation():
    return {'original':original_identity(), 'effect_sources':{
        p.relative_to(ROOT).as_posix():sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))}}


def configuration(task,policy):
    parent='recover' if policy=='effect' else 'fusion' if policy in ('effect_fast','contact_slow') else policy
    config=original_configuration(task,parent)
    return {**config,'effect_mode':'effect' if policy in ('effect','effect_fast') else
            'contact_slow' if policy=='contact_slow' else None,'parent_policy':parent}


def validate_manifest(path):
    m=read(path)
    if m['sha256']!=digest({k:v for k,v in m.items() if k!='sha256'}):
        raise ValueError('manifest identity')
    if m['implementation']!=implementation() or sha(ROOT/m['source_bundle'])!=m['source_sha256']:
        raise ValueError('implementation/source changed since pilot declaration')
    return m


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--run',action='store_true')
    args=p.parse_args()
    out=args.out.resolve()
    if not args.run:
        out.mkdir(exist_ok=False,parents=True)
        cases=[{'id':f'{task}_s{seed}_{policy}','task':task,'seed':seed,'policy':policy}
               for seed in (0,1,2) for task in TASKS for policy in POLICIES]
        m={'schema':'effect-recovery-pilot-v1','split':'development','source':0,
           'source_bundle':SOURCES[0],'source_sha256':sha(ROOT/SOURCES[0]),
           'implementation':implementation(),'cases':cases,'model_calls_per_episode':0,
           'workers':3,'watchdog_s':150,'notes':['All seeds and source are development-exposed.',
           'Three selected single-arm tasks; not an all-task success estimate.',
           'Every arm retains the same native 50-step horizon. No reset during an episode.',
           'Effect repair is handwritten; no claim of autonomous synthesis or novel validated algorithm.']}
        m['sha256']=digest(m)
        write_new(out/'manifest.json',m)
        print(json.dumps({'cases':len(cases),'sha256':m['sha256']}))
        return
    manifest=out/'manifest.json'
    m=validate_manifest(manifest)
    def run(case):
        dest=out/case['id']
        receipt=run_process([sys.executable,'-m','repro.effect_recovery.episode',
             '--manifest',str(manifest),'--case',case['id']],ROOT,dest/'process.log',150)
        write_new(dest/'process.json',receipt)
        result=read(dest/'result.json') if (dest/'result.json').exists() else {}
        print(json.dumps({'case':case['id'],'success':result.get('success'),
                          'status':result.get('status'),'process':receipt['exit_code']}),flush=True)
        return receipt
    with ThreadPoolExecutor(max_workers=m['workers']) as pool:
        receipts=list(pool.map(run,m['cases']))
    print(json.dumps({'completed':len(receipts),'nonzero':sum(r['exit_code']!=0 for r in receipts)}))


if __name__=='__main__':
    main()
