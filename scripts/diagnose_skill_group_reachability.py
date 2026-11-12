"""Replay the exposed rejection through prior and reachability-aware compilers."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new
from repro.skill_group_suites.compiler import compile_groups as prior_compile
from repro.skill_group_reachability.compiler import compile_groups as revised_compile
from scripts.run_skill_group_continual_v3 import implementation as frozen_implementation


def diagnose(root):
    manifest_path = root / 'manifest.json'
    manifest = verify_seal(read(manifest_path))
    if manifest['implementation'] != frozen_implementation():
        raise ValueError('existing experiment implementation changed')
    base = root / 'search/order0/joint/stage2'
    response_path = base / 'proposal/response.body'
    result = read(base / 'proposal/result.json')
    if result['status'] != 'invalid_proposal' or result['response_sha256'] != sha(response_path):
        raise ValueError('expected unchanged rejected proposal')
    response = read(response_path)
    population = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
    inputs = {p.relative_to(ROOT).as_posix(): sha(p) for p in
              (manifest_path, response_path, base / 'proposal/result.json', base / 'view.json', base / 'rejection.json')}
    programs = sorted({c['program'] for c in manifest['cases'] if c['split'] == 'development'})
    rows = []
    for index in programs:
        path = root / 'parents' / f'{index}.json'
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        parent = read(path)
        for candidate in population['candidates']:
            for version in candidate['versions']:
                policy = {'kind': 'fixed', 'version': version['id']}
                row = {'parent': index, 'candidate': candidate['id'], 'fixed_version': version['id']}
                for label, compiler in (('prior', prior_compile), ('revised', revised_compile)):
                    try:
                        product = compiler(parent, candidate['structure'], candidate['versions'],
                            {'kind': 'reachability_static_replay', 'candidate': candidate['id']}, policy)
                        row[label] = {'native_validation_passed': True, 'program_sha256': product['program']['sha256']}
                    except (ValueError, TypeError, SyntaxError, KeyError) as exc:
                        row[label] = {'native_validation_passed': False, 'error_type': type(exc).__name__, 'error': str(exc)}
                rows.append(row)
    files = [Path(__file__), *sorted((ROOT / 'repro/skill_group_reachability').glob('*.py'))]
    return {'schema': 'skill-reachability-static-replay-v1',
            'manifest_sha256': manifest['sha256'], 'frozen_implementation_unchanged': True,
            'inputs': inputs, 'revised_implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in files},
            'summary': {label: {'passed': sum(r[label]['native_validation_passed'] for r in rows), 'combinations': len(rows)}
                        for label in ('prior', 'revised')}, 'rows': rows,
            'new_model_calls': 0, 'new_native_episodes': 0,
            'scope': 'Both candidates from one exposed rejected proposal, all six seen source programs and every fixed version. Static validation only, not skill efficacy or native physical parity. No frozen run is changed.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = diagnose(args.root.resolve())
    write_new(args.out, report)
    print(json.dumps(report['summary']), flush=True)
