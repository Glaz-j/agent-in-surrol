"""Publish first, then dispatch the fixed 900-case full normal benchmark."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.effect_benchmark.protocol import STAGE,BASELINE,cases,implementation,validate_manifest,sha
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest
from repro.paired.suite import suite_lock
from repro.paired.process_watchdog import run_process
from repro.stress.scenarios import specification
from scripts.run_confirmation_matrix import terminal_outcome


def prepare(root):
    inputs=[BASELINE,'docs/effect-benchmark-protocol-v1.md',
            'results/effect-source-pilot-v1-20261112/combined/comparison.json']
    m={'schema':'effect-benchmark-manifest-v1','stage':STAGE,
       'created_utc':datetime.now(timezone.utc).isoformat(),
       'preparation_head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
       'implementation':implementation(),'cases':cases(),'lanes':4,'watchdog_s':150,
       'scenarios':{'clean':specification('clean')},
       'authorization':'User requested full experiments after small pilot did not pass its advancement gate.',
       'scope':'Full normal coverage on already exposed seeds, not a fresh independent test.',
       'evidence':[{'path':p,'sha256':sha(ROOT/p)} for p in inputs]}
    m['sha256']=digest(m)
    root.mkdir(parents=True,exist_ok=False)
    write_new(root/'manifest.json',m)
    validate_manifest(root/'manifest.json')
    print(json.dumps({'planned':len(m['cases']),'sha256':m['sha256']}))


def execute(root):
    mp=root/'manifest.json';m=validate_manifest(mp)
    published=subprocess.check_output(['git','show','origin/main:'+mp.relative_to(ROOT).as_posix()],cwd=ROOT)
    if json.loads(published)!=m:raise ValueError('publish manifest before execution')
    stop=threading.Event()
    def worker(lane):
        try:
            for c in lane:
                if stop.is_set():return
                folder=root/c['id']
                if (folder/'process.json').exists():
                    r=read(folder/'result.json') if (folder/'result.json').exists() else {}
                    if not terminal_outcome(c,read(folder/'process.json'),r):
                        raise RuntimeError('prior fault retained; no automatic replacement')
                    continue
                if folder.exists():raise RuntimeError('live or unclassified attempt')
                receipt=run_process([sys.executable,'-m','repro.effect_benchmark.episode',
                    '--manifest',str(mp),'--case',c['id']],ROOT,folder/'process.log',150)
                write_new(folder/'process.json',receipt)
                r=read(folder/'result.json') if (folder/'result.json').exists() else {}
                print(json.dumps({'id':c['id'],'success':r.get('success'),'status':r.get('status'),
                                 'steps':r.get('env_steps'),'process':receipt}),flush=True)
                if not terminal_outcome(c,receipt,r):raise RuntimeError('execution fault retained; dispatch stopped')
        except BaseException:
            stop.set();raise
    with suite_lock(root),ThreadPoolExecutor(max_workers=4) as pool:
        futures=[pool.submit(worker,m['cases'][i::4]) for i in range(4)]
        for f in futures:f.result()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--run',action='store_true')
    a=p.parse_args();execute(a.out.resolve()) if a.run else prepare(a.out.resolve())


if __name__=='__main__':main()
