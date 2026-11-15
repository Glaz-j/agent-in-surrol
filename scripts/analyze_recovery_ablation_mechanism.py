"""Locate recorded interventions in the layout-sensitive ablation cases."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal


def analyze(out, audit_path):
    audit = read(audit_path)
    m = verify_seal(read(out/'manifest.json'))
    if not audit['audit_valid'] or not audit['complete_valid'] or audit['manifest_sha256'] != m['sha256']:
        raise ValueError('complete matching native audit required')
    terminal = read(out/'results.json')
    if sha(out/'results.json') != audit['terminal_sha256']:
        raise ValueError('terminal audit binding differs')
    bindings = {audit_path.relative_to(ROOT).as_posix(): sha(audit_path)}
    matrices = {}
    arms = ('full', 'full_original_layout', 'full_uniform_layout', 'full_simple_body')
    for arm in arms:
        p = out/'matrices/evaluation'/f'{arm}.json'
        if sha(p) != terminal['matrix_sha256'][arm]: raise ValueError('matrix drift')
        matrices[arm] = read(p)
        bindings[p.relative_to(ROOT).as_posix()] = sha(p)
    selected = [c for c in m['cases'] if matrices['full'][c['id']]['result']['success']
                and any(not matrices[a][c['id']]['result']['success'] for a in arms[1:3])]
    evidence = []
    for case in selected:
        record = {'case': case, 'arms': {}}
        for arm in arms:
            row = matrices[arm][case['id']]
            d = (out/row['result_path']).parent
            p = d/'native_runtime/messages.json'
            if sha(p) != row['result']['evidence_sha256']['native_runtime/messages.json']:
                raise ValueError('audited transcript drift')
            bindings[p.relative_to(ROOT).as_posix()] = sha(p)
            app_path = out/'prepared-applications'/arm/f'{case["program"]}.json'
            if sha(app_path) != m['inputs'][app_path.relative_to(out).as_posix()]:
                raise ValueError('compiled source drift')
            bindings[app_path.relative_to(ROOT).as_posix()] = sha(app_path)
            app = read(app_path)
            checkpoint = None
            events = []
            for message in read(p):
                if message.get('role') != 'tool': continue
                payload = json.loads(message['content'])
                for line in payload.get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        checkpoint = json.loads(line.split(' ', 1)[1])
                    if line.startswith('EVOLUTION_INTERVENTION '):
                        event = json.loads(line.split(' ', 1)[1])
                        if not event.get('fired'): continue
                        if checkpoint is None: raise ValueError('intervention without preceding checkpoint')
                        index = checkpoint['index']
                        cells = app['program']['candidate']['cells']
                        events.append({'checkpoint': checkpoint, 'intervention': event,
                            'preceding_source_cell': cells[index+1]['code'],
                            'next_source_cell': cells[index+2]['code'] if index+2 < len(cells) else None})
            record['arms'][arm] = {'success': row['result']['success'],
                'physical_steps': row['result']['env_steps'], 'fired_interventions': events,
                'extra_cuts': len(app['layout']['selected'])}
        evidence.append(record)
    return {'schema': 'recovery-layout-mechanism-v1', 'audit_sha256': sha(audit_path),
        'manifest_sha256': m['sha256'], 'analyzer_sha256': sha(__file__),
        'input_sha256': bindings, 'layout_gain_cases': evidence,
        'additional_native_attempts': 0, 'additional_model_attempts': 0,
        'scope': 'post-hoc localization of observed intervention timing; the entire layout is ablated, '
                 'not each added cut separately. Recorded timing does not prove an event-level treatment effect.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    print(json.dumps({'layout_gain_cases': len(result['layout_gain_cases']),
                      'additional_native_attempts': 0, 'additional_model_attempts': 0}))


if __name__ == '__main__': main()
