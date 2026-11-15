"""Check single-component contrasts in completed recovery ablations."""
import argparse
import ast
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new

CONTRASTS = (('full', 'full_simple_body', 'repair_body', 'pl_repair'),
             ('full_simple_body', 'actions_simple', 'monitor_expression', 'pl_monitor'))
PAIR_FIELDS = ('initial_scene_sha256', 'initial_observation_sha256', 'initial_images',
               'trajectory_seed', 'trajectory_sha256', 'scenario_sha256')


def normalized_cells(program, function):
    cells = program.get('candidate', {}).get('cells')
    if cells is None:
        return program['responses']
    normalized = []
    for cell in cells:
        tree = ast.parse(cell['code'])
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == function:
                node.body = [ast.Pass()]
        normalized.append((cell['title'], ast.dump(tree, include_attributes=False)))
    return normalized


def check(root):
    manifest = verify_seal(read(root/'manifest.json'))
    bindings = {}

    def bound(path, expected=None):
        value = sha(path)
        if expected is not None and value != expected:
            raise ValueError('artifact changed: ' + str(path))
        bindings[path.relative_to(ROOT).as_posix()] = value
        return read(path)

    bound(root/'manifest.json')
    plans = bound(root/'plans.json', manifest['inputs']['plans.json'])
    cases = {c['id']: c for c in manifest['cases']}
    matrices, programs = {}, {}
    arms = sorted({a for c in CONTRASTS for a in c[:2]})
    for arm in arms:
        checkpoint = bound(root/'checkpoints'/f'{arm}.json')
        matrix = matrices[arm] = bound(root/'matrices/evaluation'/f'{arm}.json', checkpoint['matrix_sha256'])
        if (set(matrix) != set(cases) or not all(row['valid'] for row in matrix.values())
                or checkpoint['valid'] != len(cases) or checkpoint['cases'] != len(cases)):
            raise ValueError('complete valid arm required')
        programs[arm] = {}
        for pid in sorted({c['program'] for c in cases.values()}):
            rel = f'prepared-applications/{arm}/{pid}.json'
            prepared = bound(root/rel, manifest['inputs'][rel])
            actual = bound(root/f'applications/evaluation/{arm}/{pid}.json')
            if actual != prepared:
                raise ValueError('executed application differs from frozen application')
            programs[arm][pid] = actual['program']
        for cid, row in matrix.items():
            path = root/row['result_path']
            result = bound(path, row['receipt']['result_sha256'])
            if result != row['result'] or result['program_sha256'] != programs[arm][cases[cid]['program']]['sha256']:
                raise ValueError('executed program/result mismatch')
    contrasts = []
    for before, after, field, function in CONTRASTS:
        a, b = copy.deepcopy(plans[before]), copy.deepcopy(plans[after])
        a['candidate']['pair'][field] = b['candidate']['pair'][field] = '<omitted component>'
        if a != b:
            raise ValueError('more than one planned component differs')
        for pid in programs[before]:
            if normalized_cells(programs[before][pid], function) != normalized_cells(programs[after][pid], function):
                raise ValueError('compiled code differs outside nominated function')
        gains, regressions = [], []
        for cid in cases:
            a, b = matrices[before][cid]['result'], matrices[after][cid]['result']
            if any(a[key] != b[key] for key in PAIR_FIELDS):
                raise ValueError('initial-state pairing differs')
            if b['success'] and not a['success']:
                gains.append(cid)
            if a['success'] and not b['success']:
                regressions.append(cid)
        contrasts.append({'before': before, 'after': after, 'isolated_field': field,
                          'isolated_compiled_function': function, 'cases': len(cases),
                          'source_programs': len(programs[before]), 'gains': gains, 'regressions': regressions,
                          'physical_step_difference': sum(matrices[after][c]['result']['env_steps'] - matrices[before][c]['result']['env_steps'] for c in cases),
                          'state_query_difference': sum(matrices[after][c]['result']['public_state_queries'] - matrices[before][c]['result']['public_state_queries'] for c in cases)})
    return {'schema': 'recovery-component-isolation-v1', 'manifest_sha256': manifest['sha256'],
            'checker_sha256': sha(__file__), 'input_sha256': bindings, 'contrasts': contrasts,
            'complete_study_audit': False, 'additional_native_attempts': 0, 'additional_model_attempts': 0,
            'scope': 'Completed-arm single-component code and paired-outcome checks. ECM fallback programs '
                     'remain unchanged. Full native execution/cost audit still required. '
                     'Whole-episode component contrasts do not identify effects of individual interventions '
                     'or establish generalization beyond these exposed historical cases.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = check(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({'contrasts': result['contrasts']}))


if __name__ == '__main__':
    main()
