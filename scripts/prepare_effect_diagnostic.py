"""Declare an explicitly exposed failure-diagnostic panel, without rerunning a result."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.effect_recovery.suite import validate_manifest,POLICIES,TASKS
from repro.offline.bundle import write_new
from repro.offline.identity import digest

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('parent',type=Path)
p.add_argument('--out',type=Path,required=True)
args=p.parse_args()
m=copy.deepcopy(validate_manifest(args.parent))
m.pop('sha256')
m['panel']='known-failure-diagnostic'
m['parent_manifest_sha256']=__import__('hashlib').sha256(args.parent.read_bytes()).hexdigest()
m['cases']=[{'id':f'{task}_s1000_{policy}','task':task,'seed':1000,'policy':policy}
            for task in TASKS for policy in POLICIES]
m['notes']=['Selected AFTER inspecting historical failure traces and partial pilot results.',
            'Seed 1000 is already exposed; new executions are development diagnostics, not independent tests.',
            'Includes all three pilot tasks and all six arms at the same seed; no outcome-conditioned replacement.',
            'Keep this 18-case panel separate from the original 54-case pilot.',
            'Algorithm and physical budget are identical to the first pilot.']
m['sha256']=digest(m)
args.out.mkdir(parents=True,exist_ok=False)
write_new(args.out/'manifest.json',m)
print(json.dumps({'cases':len(m['cases']),'sha256':m['sha256']}))
