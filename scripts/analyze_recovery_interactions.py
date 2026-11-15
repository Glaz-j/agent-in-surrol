"""Inspect completed-arm interaction cases without executing new episodes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new

ARMS = ('original', 'actions_only', 'recovery_only', 'full', 'simple')
PAIR_FIELDS = ('initial_scene_sha256', 'initial_observation_sha256', 'initial_images',
               'trajectory_seed', 'trajectory_sha256', 'scenario_sha256')
STATE_FIELDS = ('arm', 'step', 'steps_left', 'holding', 'tip_pos', 'grasp_point',
                'object_pos', 'desired_goal', 'goal_dist', 'success', 'world_scale')


def analyze(out):
    manifest = verify_seal(read(out/'manifest.json'))
    bindings = {}

    def bound(path, expected=None):
        actual = sha(path)
        if expected is not None and actual != expected:
            raise ValueError('artifact drift: ' + str(path))
        bindings[path.relative_to(ROOT).as_posix()] = actual
        return read(path)

    bound(out/'manifest.json')
    cases = {case['id']: case for case in manifest['cases']}
    matrices = {}
    for arm in ARMS:
        checkpoint = bound(out/'checkpoints'/f'{arm}.json')
        matrix = bound(out/'matrices/evaluation'/f'{arm}.json', checkpoint['matrix_sha256'])
        if (set(matrix) != set(cases) or checkpoint['arm'] != arm
                or checkpoint['cases'] != len(cases) or checkpoint['valid'] != len(cases)
                or not all(row['valid'] for row in matrix.values())
                or checkpoint['successes'] != sum(bool(row['result']['success']) for row in matrix.values())):
            raise ValueError('incomplete or inconsistent arm: ' + arm)
        matrices[arm] = matrix
    patterns = {}
    for cid in cases:
        baseline = matrices['original'][cid]['result']
        for arm in ARMS:
            if any(matrices[arm][cid]['result'][key] != baseline[key] for key in PAIR_FIELDS):
                raise ValueError('initial pairing differs: ' + cid)
        patterns[cid] = ''.join(str(int(bool(matrices[a][cid]['result']['success']))) for a in ARMS[:4])

    # Includes every combination-only gain, adverse interaction, and full failure.
    selected = [cid for cid in cases if patterns[cid] in ('0001', '0010')
                or not matrices['full'][cid]['result']['success']]
    records = []
    for cid in selected:
        record = {'case': cases[cid], 'outcome_pattern': patterns[cid], 'arms': {}}
        for arm in ARMS:
            row = matrices[arm][cid]
            path = out/row['result_path']
            result = bound(path)
            if result != row['result']:
                raise ValueError('matrix/result mismatch')
            directory = path.parent
            evidence = {}
            for name in ('native_runtime/messages.json', 'public_trace.json', 'final_state.json'):
                evidence[name] = bound(directory/name, result['evidence_sha256'][name])
            app_path = out/'prepared-applications'/arm/f'{cases[cid]["program"]}.json'
            app = bound(app_path, manifest['inputs'][app_path.relative_to(out).as_posix()])
            checkpoints, events = [], []
            for message in evidence['native_runtime/messages.json']:
                if message.get('role') != 'tool':
                    continue
                for line in json.loads(message['content']).get('stdout', '').splitlines():
                    if line.startswith('EVOLUTION_CHECKPOINT '):
                        checkpoints.append(json.loads(line.split(' ', 1)[1]))
                    elif line.startswith('EVOLUTION_INTERVENTION '):
                        if not checkpoints:
                            raise ValueError('intervention has no checkpoint')
                        events.append({'checkpoint_index': checkpoints[-1]['index'],
                                       'checkpoint_step': checkpoints[-1]['step'],
                                       **json.loads(line.split(' ', 1)[1])})
            calls = []
            for call in evidence['public_trace.json']:
                states = call.get('before', [])
                calls.append({'name': call['name'], 'arguments': call['arguments'],
                              'before': [{k: state.get(k) for k in STATE_FIELDS} for state in states]})
            cells = app.get('program', {}).get('candidate', {}).get('cells', [])
            record['arms'][arm] = {
                'success': result['success'], 'physical_steps': result['env_steps'],
                'state_queries': result['public_state_queries'], 'checkpoints': checkpoints,
                'interventions': events, 'public_call_sequence': calls,
                'final_state': evidence['final_state.json'],
                'source_cells': [cell for cell in cells if cell['title'] != 'monitor-runtime'],
            }
        records.append(record)
    return {
        'schema': 'recovery-completed-arm-interaction-traces-v1',
        'manifest_sha256': manifest['sha256'], 'analyzer_sha256': sha(__file__),
        'arm_order_for_patterns': list(ARMS[:4]), 'pattern_counts': dict(Counter(patterns.values())),
        'selected_cases': records, 'input_sha256': bindings,
        'complete_study_audit': False, 'additional_native_attempts': 0, 'additional_model_attempts': 0,
        'scope': 'Post-hoc descriptive traces on previously exposed historical cases. All five '
                 'completed matrices have complete valid coverage and matched initial conditions. '
                 'This checks artifact bindings, not the complete native execution audit. '
                 'Different arms have different physical prefixes; these are not isolated '
                 'event-level intervention effects. Cached checkpoints may be stale; '
                 'public_call_sequence records instrumented pre-call states for analysis only. '
                 'Do not use evaluation-only success or goal-distance fields as controller inputs.',
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({'selected_cases': len(result['selected_cases']),
                      'pattern_counts': result['pattern_counts'],
                      'additional_native_attempts': 0, 'additional_model_attempts': 0}))


if __name__ == '__main__':
    main()
