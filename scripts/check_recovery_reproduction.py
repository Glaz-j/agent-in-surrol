"""Compare a completed original/full arm before the whole ablation finishes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new, verify_seal

PRIOR = 'runs/adaptive-monitor-factorial-v1-20261112'
FIELDS = ('initial_scene_sha256', 'initial_observation_sha256', 'initial_images',
          'trajectory_seed', 'trajectory_sha256', 'scenario_sha256',
          'success', 'env_steps', 'public_state_queries')


def compare(out, arm):
    m = verify_seal(read(out/'manifest.json'))
    if m['schema'] != 'recovery-winner-ablation-v1' or m['cohort'] != 'historical':
        raise ValueError('historical ablation required')
    previous = 'random_search' if arm == 'full' else 'original'
    old_path = ROOT/PRIOR/'matrices/evaluation'/f'{previous}.json'
    path = out/'matrices/evaluation'/f'{arm}.json'
    checkpoint_path = out/'checkpoints'/f'{arm}.json'
    if sha(old_path) != m['external_inputs'][old_path.relative_to(ROOT).as_posix()]:
        raise ValueError('historical matrix changed')
    if sha(path) != read(checkpoint_path)['matrix_sha256']:
        raise ValueError('completed-arm matrix binding differs')
    old, new = read(old_path), read(path)
    if set(old) != set(new) or set(new) != {c['id'] for c in m['cases']}:
        raise ValueError('historical case coverage differs')
    bindings = {p.relative_to(ROOT).as_posix(): sha(p) for p in (path, old_path, checkpoint_path)}
    differences = []
    for cid, a in old.items():
        b = new[cid]
        if not (a['valid'] and b['valid']):
            differences.append({'case': cid, 'reason': 'invalid_execution'})
            continue
        changed = [k for k in FIELDS if a['result'][k] != b['result'][k]]
        for filename in ('actions.json', 'final_state.json'):
            files = [(ROOT/PRIOR/a['result_path']).parent/filename, (out/b['result_path']).parent/filename]
            for p, row in zip(files, (a, b)):
                h = sha(p)
                if h != row['result']['evidence_sha256'][filename]:
                    raise ValueError('physical evidence changed: '+p.relative_to(ROOT).as_posix())
                bindings[p.relative_to(ROOT).as_posix()] = h
            if bindings[files[0].relative_to(ROOT).as_posix()] != bindings[files[1].relative_to(ROOT).as_posix()]:
                changed.append(filename)
        if changed: differences.append({'case': cid, 'fields': changed})
    return {'schema': 'recovery-completed-arm-reproduction-v1', 'comparison_valid': True,
        'arm': arm, 'manifest_sha256': m['sha256'], 'checker_sha256': sha(__file__),
        'cases': len(new), 'old_successes': sum(bool(r['valid'] and r['result']['success']) for r in old.values()),
        'new_successes': sum(bool(r['valid'] and r['result']['success']) for r in new.values()),
        'exact_physical_and_query_reproduction': not differences, 'differences': differences,
        'input_sha256': bindings, 'complete_study_audit': False,
        'scope': 'completed-arm comparison only; full execution/variant/cost audit remains required',
        'additional_native_attempts': 0, 'additional_model_attempts': 0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--arm', choices=('original', 'full'), required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = compare(args.root.resolve(), args.arm)
    write_new(args.out, result)
    print(json.dumps({k: result[k] for k in ('arm', 'cases', 'new_successes', 'exact_physical_and_query_reproduction')}))
    return 0 if result['exact_physical_and_query_reproduction'] else 2


if __name__ == '__main__': raise SystemExit(main())
