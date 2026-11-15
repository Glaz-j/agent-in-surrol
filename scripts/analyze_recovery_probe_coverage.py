"""Recompute outcome coverage of retained historical intervention samples."""
from collections import Counter
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, verify_seal, write_new


def analyze(root, audit_path):
    inputs, cache = {}, {}

    def bound(path, expected=None):
        path = path.resolve()
        if path not in cache:
            value = sha(path)
            inputs[path.relative_to(ROOT).as_posix()] = value
            cache[path] = read(path)
        if expected is not None and inputs[path.relative_to(ROOT).as_posix()] != expected:
            raise ValueError('evidence drift: ' + str(path))
        return cache[path]

    audit = bound(audit_path)
    manifest = verify_seal(bound(root/'manifest.json'))
    bound(root/'results.json', audit['results_sha256'])
    if not audit['audit_valid'] or not audit['complete_valid'] or audit['manifest_sha256'] != manifest['sha256']:
        raise ValueError('matching complete historical audit required')
    audited = {r['path']: r for r in audit['episode_rows']}

    def episode(relative):
        if (not relative.startswith(('development/', 'acquisition/'))
                or not (root/relative).resolve().is_relative_to(root)):
            raise ValueError('development evidence only')
        directory = (root/relative).parent
        receipt = bound(directory/'receipt.json')
        result = bound(directory/'result.json', receipt['result_sha256'])
        if not receipt['valid'] or not audited[directory.relative_to(root).as_posix()]['valid']:
            raise ValueError('retained sample has invalid native execution')
        models = [bound(p, result['evidence_sha256'][p.relative_to(directory).as_posix()])
                  for p in sorted((directory/'allocation/models').glob('*/result.json'))]
        if len(models) != result['model_calls'] or result.get('unknown_model_costs'):
            raise ValueError('retained sample has unknown model cost')
        value = (float(bool(result['success'])) - .005*result['env_steps']
                 - .01*result['public_state_queries'] - .000005*result['model_tokens']
                 - .0005*sum(m['wall_s'] for m in models))
        return directory, result, receipt, value

    records, totals = [], {}
    for entry in audit['learning_records']:
        pid = entry['pid']
        samples = bound(root/'learning'/pid/'samples.json')
        if len(samples) != entry['samples'] or len({s['id'] for s in samples}) != len(samples):
            raise ValueError('sample coverage differs')
        by_action = {}
        for item in samples:
            left, a, ar, av = episode(item['control_result_path'])
            right, b, br, bv = episode(item['probe_result_path'])
            if item['evidence_sha256'] != digest({'control': ar, 'probe': br}) or not math.isclose(item['value'], bv-av, rel_tol=0, abs_tol=1e-12):
                raise ValueError('paired label differs')
            for key in ('initial_scene_sha256', 'initial_observation_sha256', 'initial_images',
                        'trajectory_seed', 'trajectory_sha256', 'scenario_sha256'):
                if a[key] != b[key]:
                    raise ValueError('initial pairing differs')
            index = int(item['id'].split('/')[-2])
            decision_rel = f'allocation/decisions/{index:03d}.json'
            pa = bound(left/decision_rel, a['evidence_sha256'][decision_rel])['checkpoint']
            db = bound(right/decision_rel, b['evidence_sha256'][decision_rel])
            if pa != db['checkpoint'] or db['action'] != item['action'] or pa['features'] != item['features']:
                raise ValueError('checkpoint/action/features differ')
            aa = bound(left/'actions.json', a['evidence_sha256']['actions.json'])
            ba = bound(right/'actions.json', b['evidence_sha256']['actions.json'])
            if [x['applied'] for x in aa[:pa['step']]] != [x['applied'] for x in ba[:pa['step']]]:
                raise ValueError('physical action prefix differs')
            metrics = {'pairs': 1, 'positive_utility': int(bv-av > 0),
                       'success_gains': int(b['success'] and not a['success']),
                       'success_regressions': int(a['success'] and not b['success']),
                       'different_total_steps': int(a['env_steps'] != b['env_steps'])}
            by_action.setdefault(item['action'], Counter()).update(metrics)
            totals.setdefault(item['action'], Counter()).update(metrics)
        exclusions = Counter()
        probe_samples = []
        for stage in ('warm', 'acquired'):
            path = root/'learning'/pid/stage/'probe-results.json'
            if path.exists():
                for probe in bound(path):
                    if probe['sample'] is None:
                        exclusions[probe['excluded_reason']] += 1
                    else:
                        probe_samples.append(probe['sample'])
        if probe_samples != samples:
            raise ValueError('retained samples differ from probe results')
        records.append({'pid': pid, 'retained_samples': len(samples),
                        'scene_clusters': sorted({s['cluster'] for s in samples}),
                        'by_action': {k: dict(v) for k, v in by_action.items()},
                        'excluded_probe_samples': dict(exclusions)})
    return {'schema': 'recovery-historical-probe-label-coverage-v1',
            'manifest_sha256': manifest['sha256'], 'analyzer_sha256': sha(__file__),
            'input_sha256': inputs, 'records': records,
            'totals_by_action': {k: dict(v) for k, v in totals.items()},
            'additional_native_attempts': 0, 'additional_model_attempts': 0,
            'scope': 'Retained development sample labels reconstructed from bound native evidence, '
                     'including initial/checkpoint pairing and action-prefix checks. Excluded probe '
                     'samples are reported separately. Repeated checkpoints, conditions and candidates '
                     'share source scenes; these rows are not independent episodes or a new benchmark. '
                     'This is not a new full audit of the historical search.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    print(json.dumps({'candidates': len(result['records']), 'totals_by_action': result['totals_by_action']}))


if __name__ == '__main__':
    main()
