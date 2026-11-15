"""Report immutable completed groups while other ablation groups still run.

This is a checkpoint summary, not the final native execution/variant/cost audit.
It never reads unfinished groups or creates an admission decision.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new, verify_seal
from repro.recovery_discovery.ablation import ARMS
from scripts.report_recovery_ablation import paired, summarize


def report(root, arms):
    if not arms or len(set(arms)) != len(arms) or not set(arms) <= set(ARMS) or 'original' not in arms:
        raise ValueError('unique completed arms including original required')
    manifest = verify_seal(read(root/'manifest.json'))
    if manifest['schema'] != 'recovery-winner-ablation-v1':
        raise ValueError('ablation manifest required')
    rows, inputs = {}, {'manifest.json': sha(root/'manifest.json')}
    for arm in arms:
        matrix_path = root/'matrices/evaluation'/f'{arm}.json'
        checkpoint_path = root/'checkpoints'/f'{arm}.json'
        checkpoint = read(checkpoint_path)
        if checkpoint['arm'] != arm or checkpoint['matrix_sha256'] != sha(matrix_path):
            raise ValueError('completed checkpoint differs')
        matrix = rows[arm] = read(matrix_path)
        if set(matrix) != {c['id'] for c in manifest['cases']}:
            raise ValueError('case coverage differs')
        for path in (matrix_path, checkpoint_path):
            inputs[path.relative_to(root).as_posix()] = sha(path)
        for cid, row in matrix.items():
            expected = f'evaluation/{arm}/{cid}/result.json'
            if row['result_path'] != expected:
                raise ValueError('episode path differs')
            path = root/expected
            result = read(path) if path.exists() else None
            if result != row['result']:
                raise ValueError('native result differs from matrix')
            if result is not None:
                if row['receipt']['result_sha256'] != sha(path):
                    raise ValueError('native result receipt differs')
                inputs[expected] = sha(path)
    summaries = {arm: summarize(root, matrix) for arm, matrix in rows.items()}
    comparisons = {arm: paired(rows['original'], matrix) for arm, matrix in rows.items() if arm != 'original'}
    groups = {}
    for field in ('condition_group', 'program'):
        groups[field] = {}
        for value in sorted({c[field] for c in manifest['cases']}):
            ids = [c['id'] for c in manifest['cases'] if c[field] == value]
            subset = {arm: {cid: matrix[cid] for cid in ids} for arm, matrix in rows.items()}
            groups[field][str(value)] = {
                'summaries': {arm: summarize(root, matrix) for arm, matrix in subset.items()},
                'paired_against_original': {arm: paired(subset['original'], matrix)
                    for arm, matrix in subset.items() if arm != 'original'}}
    return {'schema': 'recovery-completed-groups-summary-v1', 'manifest_sha256': manifest['sha256'],
            'reporter_sha256': sha(__file__), 'summary_helpers_sha256': sha(ROOT/'scripts/report_recovery_ablation.py'),
            'arms': arms, 'summaries': summaries, 'paired_against_original': comparisons,
            'groups': groups, 'input_sha256': inputs, 'complete_study_audit': False,
            'scope': 'completed-group checkpoint summary; full execution, variant and cost audit still required',
            'additional_native_attempts': 0, 'additional_model_attempts': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--arms', choices=ARMS, nargs='+', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = report(args.root.resolve(), args.arms)
    write_new(args.out, result)
    print(json.dumps({'summaries': result['summaries'], 'paired_against_original': result['paired_against_original']}))


if __name__ == '__main__': main()
