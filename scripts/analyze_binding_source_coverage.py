"""Inventory existing source compatibility without running or selecting outcomes."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import SOURCES, read, sha, original_program, seal, write_new
from repro.program_learning.analysis import python_cells
from repro.recovery_rebinding.compiler import plan
from repro.recovery_memory.compiler import checked_slice
from repro.recovery_joint_state.study import direct_positions


def inventory():
    rows = []
    for source, path in SOURCES.items():
        for task in sorted(read(ROOT/path)['policies']):
            parent = original_program(source, task)
            row = {'source': source, 'task': task, 'program_sha256': parent['sha256']}
            statements = [n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
            row['source_statements'] = len(statements)
            try:
                motions = plan(parent['responses'])['motions']
                sites = []
                for motion in motions:
                    if not motion['recipes']:
                        continue
                    roots, _ = checked_slice(statements, motion['recipes'])
                    direct = direct_positions(parent, motion)
                    sites.append({'statement': motion['statement'], 'method': motion['method'],
                        'roots': roots, 'direct_roots': direct,
                        'proper_partial': bool(direct and len(direct)<len(roots))})
                row.update(status='slice_supported' if sites else 'no_supported_refresh_sites',
                           original_motions=len(motions), sites=sites,
                           online_partial_sites=sum(s['proper_partial'] and s['method']=='move_to' for s in sites))
            except ValueError as exc:
                row.update(status='slice_rejected', reason=str(exc))
            rows.append(row)
    paths = [Path(__file__), ROOT/'repro/program_learning/analysis.py',
             ROOT/'repro/recovery_rebinding/compiler.py', ROOT/'repro/recovery_memory/compiler.py',
             ROOT/'repro/recovery_joint_state/study.py']
    summary = {status:sum(r['status']==status for r in rows) for status in
               ('slice_supported','slice_rejected','no_supported_refresh_sites')}
    summary['with_online_partial_sites'] = sum(r.get('online_partial_sites',0)>0 for r in rows)
    return seal({'schema':'binding-source-compatibility-v1',
        'sources':{p:sha(ROOT/p) for p in SOURCES.values()},
        'implementation':{p.relative_to(ROOT).as_posix():sha(p) for p in paths},
        'programs':rows,'summary':summary,
        'native_attempts':0,'model_calls':0,
        'scope':'Static dependency-slice acceptance on all 30 existing, exposed source programs. '
                'Not complete candidate compilation, native execution, held-out evaluation or transfer. '
                'A supported slice does not establish a useful online intervention.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'results'):
        raise ValueError('repository result required')
    report=inventory();write_new(out,report)
    print(json.dumps(report['summary']))


if __name__=='__main__':
    main()
