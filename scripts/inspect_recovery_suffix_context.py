"""Inspect all six development sources without fitting or executing a policy."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_suffix_context.dependencies import extract

SOURCE = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
CONTROLS = ROOT/'runs/recovery-fresh-source-screen-v1-20261116'


def inspect():
    source_manifest = verify_seal(read(SOURCE/'manifest.json'))
    control_manifest = verify_seal(read(CONTROLS/'manifest.json'))
    for root, manifest in ((SOURCE, source_manifest), (CONTROLS, control_manifest)):
        for name, expected in manifest['inputs'].items():
            if sha(root/name) != expected:
                raise ValueError('frozen source/application differs')
    if len(source_manifest['cases']) != 6:
        raise ValueError('complete six-source inventory required')
    records, inputs = [], {}
    for case in source_manifest['cases']:
        source_path = SOURCE/'parents'/f"{case['program']}.json"
        app_path = CONTROLS/'prepared/none'/f"{case['program']}.json"
        parent, app = read(source_path), read(app_path)
        inputs[source_path.relative_to(ROOT).as_posix()] = sha(source_path)
        inputs[app_path.relative_to(ROOT).as_posix()] = sha(app_path)
        record = {'source': case['id'], 'parent_sha256': parent['sha256'], 'sites': []}
        if 'program' not in app:
            record.update(status='existing_control_unsupported', reason=app)
        else:
            record['status'] = 'inspected'
            for block in app['binding_policy']['blocks']:
                old = block['context']
                row = extract(parent, start_statement=block['statement']+1, roots=old['private_roots'])
                # Compare only explicit future motion-target dependencies.
                # New state-query and gripper dependencies have a wider scope
                # than the historical descriptor and are not counted as gaps.
                old_reads = {i for i, d in enumerate(old['descriptors'])
                             if any(role.startswith('target') for role in d['suffix_direct_roles'])}
                new_reads = {i for e in row['features']['events'] if e['method'] in ('move_to', 'move_to_both')
                             for role, indices in e['argument_binding_dependencies'].items() if role.startswith('xyz') for i in indices}
                row['comparison'] = {'old_suffix_direct_target_bindings': sorted(old_reads),
                    'explicit_prefix_transitive_target_bindings': sorted(new_reads),
                    'additional_transitive_target_bindings': sorted(new_reads-old_reads),
                    'scope': 'Source-only may-reads, not causal evidence that refreshing any binding is beneficial.'}
                record['sites'].append(row)
        records.append(record)
    sites = [s for r in records for s in r['sites']]
    summary = {'source_denominator': 6, 'sources_with_existing_control': sum(r['status']=='inspected' for r in records),
        'sites': len(sites), 'complete_suffixes': sum(s['features']['complete_suffix'] for s in sites),
        'partial_suffixes': sum(not s['features']['complete_suffix'] for s in sites),
        'sites_with_future_actuation': sum(any(e['kind']=='actuate' for e in s['features']['events']) for s in sites),
        'sites_with_additional_transitive_target_reads': sum(bool(s['comparison']['additional_transitive_target_bindings']) for s in sites)}
    return seal({'schema': 'recovery-suffix-source-inspection-v1', 'summary': summary,
        'implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in
            [Path(__file__), ROOT/'repro/recovery_suffix_context/dependencies.py']},
        'source_manifest_sha256': sha(SOURCE/'manifest.json'), 'control_manifest_sha256': sha(CONTROLS/'manifest.json'),
        'inputs': inputs, 'records': records, 'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Representation preflight on all exposed development sources. No policy has used these features and no recovery, transfer, or novelty claim follows.'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = inspect(); write_new(args.out, report)
    print(json.dumps(report['summary']), flush=True)


if __name__ == '__main__':
    main()
