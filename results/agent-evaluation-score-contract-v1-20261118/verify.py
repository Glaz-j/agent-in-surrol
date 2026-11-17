"""Verify the frozen scoring review against source pins; no simulator imports."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def check(value, message):
    if not value:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify(root, contract):
    protocol_path = root / 'results/agent-evaluation-formal-v1-20261117/protocol.json'
    raw = protocol_path.read_bytes()
    protocol = json.loads(raw)
    check(sha(raw) == contract['protocol_file_sha256'], 'protocol bytes differ')
    check(protocol['sha256'] == contract['protocol_sha256'], 'protocol identity differs')
    pinned = protocol['sources']['agent_runtime']['shared_sources_and_assets']['files']
    for name, digest in contract['source_sha256'].items():
        check(pinned[name] == digest == sha((root/name).read_bytes()), 'source differs: '+name)
    for key, ref in contract['references'].items():
        check(ref['path'] in contract['source_sha256'], 'unbound source reference')
        raw = (root/ref['path']).read_bytes()
        cls = next(n for n in ast.parse(raw.decode('utf-8')).body
                   if isinstance(n, ast.ClassDef) and n.name == ref['class'])
        node = next(n for n in cls.body if isinstance(n, ast.FunctionDef)
                    and n.name == ref['function'])
        check((node.lineno, node.end_lineno) == (ref['line_start'], ref['line_end']),
              'function location differs: '+key)
        excerpt = '\n'.join(raw.decode('utf-8').splitlines()[node.lineno-1:node.end_lineno])+'\n'
        check(sha(excerpt.encode('utf-8')) == ref['excerpt_sha256'], 'excerpt differs: '+key)
    expected = {'NeedleReach','NeedlePick','GauzeRetrieve','NeedleRegrasp','PegTransfer',
                'BiPegTransfer','ECMReach','MisOrient','StaticTrack','ActiveTrack'}
    tasks = contract['tasks']
    check(len(tasks) == 10 and {t['task'] for t in tasks} == expected, 'task coverage differs')
    for task in tasks:
        check(task['criterion'] and task['scored_quantity'], 'missing interpretation')
        check(task['references'] and all(k in contract['references'] for k in task['references']),
              'task has unbound references')
        active = task['task'] == 'ActiveTrack'
        check(task['horizon'] == (500 if active else 50), 'horizon differs')
        check(task['scoring_kind'] == ('adapter_fixed_horizon_survival' if active
                                     else 'native_success_event'), 'scoring kind differs')
    check(contract['model_calls_added'] == contract['environment_executions_added'] == 0
          and contract['scoring_changed'] is False, 'read-only scope differs')
    return {'verified_tasks':len(tasks),'frozen_source_files':len(contract['source_sha256']),
            'verified_source_functions':len(contract['references']),
            'interpretation':'Source provenance verified; prose semantics remain a manual review.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--contract',type=Path,default=Path(__file__).with_name('contract.json'))
    args = parser.parse_args()
    print(json.dumps(verify(args.repo,json.loads(args.contract.read_bytes()))))
