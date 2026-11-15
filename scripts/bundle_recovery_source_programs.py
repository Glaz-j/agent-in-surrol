"""Freeze new native source batches and inventory every planned source."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,write_new,original_program
from repro.program_learning.analysis import python_cells
from repro.recovery_rebinding.compiler import plan
from repro.recovery_memory.compiler import checked_slice
from repro.recovery_binding_learning.context import extract as context
from repro.recovery_native_sources.bundle import extract,verify
from repro.recovery_native_sources.registry import registered
from scripts import acquire_recovery_source_programs as collector

SOURCE=ROOT/'runs/recovery-fresh-source-acquisition-v1-20261116'
PROOF=ROOT/'results/recovery-fresh-source-acquisition-v1-20261116/final-audit.json'


def inventory(mapping):
    rows=[]
    with registered(mapping) as bundles:
        for index,bundle in bundles.items():
            verify(bundle)
            for task in collector.TASKS:
                row={'source_id':index,'generation_seed':bundle['generation_seed'],'task':task}
                if task in bundle['unavailable']:
                    rows.append({**row,'status':'invalid_native_source','details':bundle['unavailable'][task]})
                    continue
                parent=original_program(index,task)
                row.update(program_sha256=parent['sha256'],response_sequence_sha256=digest(parent['responses']))
                try:
                    statements=[n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
                    row['structural_code_sha256']=digest([ast.dump(n,include_attributes=False) for n in statements])
                    sites=[]
                    for motion in plan(parent['responses'])['motions']:
                        if not motion['recipes']:continue
                        roots,_=checked_slice(statements,motion['recipes'])
                        spec=context(parent,motion)
                        sites.append({'statement':motion['statement'],'method':motion['method'],
                                      'root_count':len(roots),'canonical_context':spec})
                    row.update(status='slice_supported' if sites else 'no_supported_refresh_sites',sites=sites)
                except (ValueError,SyntaxError,TypeError,KeyError) as exc:
                    row.update(status='slice_rejected',reason=type(exc).__name__+': '+str(exc))
                rows.append(row)
    if len(rows)!=6:raise ValueError('source inventory denominator changed')
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'results'):raise ValueError('repository result directory required')
    bundles={100+i:extract(SOURCE,PROOF,seed,100+i) for i,seed in enumerate(collector.SEEDS)}
    out.mkdir(parents=True,exist_ok=False)
    mapping={i:(out/f'source-{i}.json').relative_to(ROOT).as_posix() for i in bundles}
    for i,value in bundles.items():write_new(ROOT/mapping[i],value)
    rows=inventory(mapping)
    files=[Path(__file__),*[ROOT/'repro/recovery_native_sources'/name for name in
        ('__init__.py','bundle.py','registry.py','episode.py')],
        ROOT/'repro/recovery_rebinding/compiler.py',ROOT/'repro/recovery_memory/compiler.py',
        ROOT/'repro/recovery_binding_learning/context.py']
    report=seal({'schema':'fresh-native-source-inventory-v1','source_audit_sha256':sha(PROOF),
        'bundles':{str(i):{'path':path,'sha256':sha(ROOT/path)} for i,path in mapping.items()},
        'implementation':{p.relative_to(ROOT).as_posix():sha(p) for p in files},'programs':rows,
        'summary':{s:sum(r['status']==s for r in rows) for s in
            ('invalid_native_source','slice_supported','no_supported_refresh_sites','slice_rejected')},
        'new_model_calls':0,'new_native_attempts':0,
        'scope':'All six source acquisitions, including invalid or unsupported sources. Static slice/context compatibility only; not full candidate compilation, native replay or transfer.'})
    write_new(out/'inventory.json',report)
    print(json.dumps(report['summary']))


if __name__=='__main__':main()
