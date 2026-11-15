"""Inspect public operation geometry behind the audited applicability mistakes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, digest
from scripts.analyze_recovery_joint_screening import analyze as screening_analysis, events


def leaf(model, features):
    node, path = model['tree'], ''
    while node['kind'] == 'split':
        left = features[node['feature']] <= node['threshold']
        path += 'L' if left else 'R'
        node = node['left' if left else 'right']
    return path, node


def geometry(point):
    state = point['cached_state']
    target, grasp = point['last_move']['target_xyz'], state['grasp_point']
    scale = max(0.000001, .01*state['world_scale'])
    return {'target_to_cached_grasp_offset_in_action_units': [(t-g)/scale for t, g in zip(target, grasp)],
            'context': {'reached': bool(point['features'][0]), 'closed_jaw': bool(point['features'][3]),
                        'cached_holding': bool(point['features'][4]), 'arms': int(point['features'][7]*2)}}


def analyze(out, audit_path, mechanism_path):
    mechanism = read(mechanism_path)
    if mechanism != screening_analysis(out, audit_path):
        raise ValueError('screening mechanism evidence changed')
    terminal = read(out/'results.json')
    directory = out/'learning/fixed_simple'
    record = read(directory/'record.json')
    if sha(directory/'record.json') != terminal['record_sha256']['fixed_simple']:
        raise ValueError('simple-body training changed')
    model, samples, probes = record['model'], read(directory/'samples.json'), read(directory/'probes.json')
    if digest(samples) != model['samples_sha256']:
        raise ValueError('training sample/model binding differs')
    probe_by_id = {p['sample']['id']: p for p in probes if p['sample'] is not None}
    regions, cases = {}, []
    for failure in mechanism['regressions_against_simple']:
        site = failure['first_missed_repair_at_common_prefix']
        if site is None:
            continue
        cid = failure['case']
        directory = out/'screening/joint_learned'/cid
        point = next(p for p, e in events(directory) if p['index'] == site['checkpoint'])
        path, node = leaf(model, point['features'])
        cases.append({'case': cid, 'checkpoint': point['index'], 'leaf': path, **geometry(point)})
        if path in regions:
            continue
        members = []
        for sample in samples:
            if leaf(model, sample['features'])[0] != path:
                continue
            p = probe_by_id[sample['id']]
            if p['sample'] != sample or sample['features'] != p['point']['features']:
                raise ValueError('probe/sample context differs')
            if sample['evidence_sha256'] != digest({'control': record['controls'][p['case']]['receipt'],
                                                   'probe': p['row']['receipt']}):
                raise ValueError('paired sample evidence differs')
            members.append({'sample_id': sample['id'], 'cluster': sample['cluster'],
                            'control_success': sample['control_success'], 'probe_success': sample['probe_success'],
                            'utility_change': sample['value'], **geometry(p['point'])})
        regions[path] = {'mean_effect': node['mean_effect'], 'members': members}
    return {'schema': 'recovery-applicability-operation-aliasing-v1', 'audit_sha256': sha(audit_path),
            'screening_mechanism_sha256': sha(mechanism_path), 'simple_model_sha256': model['sha256'],
            'training_regions': regions, 'screening_divergences': cases,
            'candidate_observable': '(target[2] - previous.grasp_point[2]) / max(0.000001, 0.01 * state.world_scale)',
            'new_native_attempts': 0, 'new_model_requests': 0,
            'scope': 'Post-hoc representation diagnostic. Relative target geometry separates some observed '
                     'operations that share the old categorical context; no new monitor was fitted or deployed. '
                     'This does not prove geometry alone fixes transfer, or establish a novel method. '
                     'Fresh scenes and a fixed-library comparator are required.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--mechanism', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve(), args.mechanism.resolve())
    if args.out.exists():
        if read(args.out) != result:
            raise ValueError('stored representation diagnostic differs')
    else:
        write_new(args.out, result)
    print(json.dumps({'training_regions': len(result['training_regions']),
                      'screening_divergences': len(result['screening_divergences']),
                      'new_native_attempts': 0, 'new_model_requests': 0}))


if __name__ == '__main__':
    main()
