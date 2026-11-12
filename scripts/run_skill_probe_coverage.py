"""Paid paired acquisition comparison on exposed development scenes only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.skill_group_learning_v3.engine import matrix, acquire as temporal_acquire
from repro.skill_probe_coverage.engine import acquire as feasible_acquire
from scripts.run_skill_group_factorial_v3 import implementation as native_implementation

SOURCE = 'runs/skill-group-factorial-v3-20261113'
ARMS = ('temporal', 'guard_feasible')


def implementation():
    files = [Path(__file__).resolve(), *sorted((ROOT/'repro/skill_probe_coverage').glob('*.py'))]
    return {'native': native_implementation(),
            'coverage': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    source = ROOT/SOURCE
    previous = verify_seal(read(source/'manifest.json'))
    cases = [c for c in previous['cases'] if c['split'] == 'development']
    seed = read(source/'seed-candidate.json')
    if len(cases) != 12 or len(seed['candidate']['versions']) != 2:
        raise ValueError('unexpected fixed acquisition diagnostic size')
    external = {f'{SOURCE}/{name}': sha(source/name) for name in ('manifest.json', 'seed-candidate.json')}
    out.mkdir(parents=True, exist_ok=False)
    for i in sorted({c['program'] for c in cases}):
        path = source/'parents'/f'{i}.json'
        external[path.relative_to(ROOT).as_posix()] = sha(path)
        write_new(out/'parents'/f'{i}.json', read(path))
    write_new(out/'seed-candidate.json', seed)
    manifest = seal({'schema': 'skill-probe-coverage-v1', 'implementation': implementation(),
        'external_inputs': external, 'inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*.json'))},
        'cases': cases, 'arms': list(ARMS), 'checkpoint_cap_per_case': 2,
        'workers': 2, 'watchdog_s': 150, 'model_timeout_s': 75,
        'limits': {'rollout': 204, 'model_call': 0}, 'budget_owner': 'skill_probe_coverage_v1',
        'notes': [
            'Triggered by zero applied bodies in all 24 cap-one V3 seed probes. This is an exposed-development acquisition diagnostic, not held-out confirmation or a new method superiority result.',
            'Both arms use the exact same Astra candidate, two probes per case/version ceiling, full paired native continuation, fixed-version trials and unchanged competence fitting. Temporal picks first/farthest; guard_feasible first excludes structurally impossible sites per version.',
            'The guard interpreter uses only public method and immutable group structure. Arguments, local memory and observed features remain unknown. Unsupported constructs remain possible. Selection makes no claim that bodies will actually apply.',
            'Twelve shared original trials plus at most 96 per arm = 204 native executions. Scope/guard exclusions may reduce actual spending; rejected and invalid executions retain costs. No extra or automatic model calls.',
            'The original V3 factorial is unchanged and continues under its frozen selector. Earlier candidate generation and experiments are historical costs, not free training or new calls in this diagnostic.',
            'All scene success results are development results. Primary measurements are actual body coverage, paired intervention effects, total native cost, and learned versus fixed completion; no evaluation or continual-learning claim is made.']})
    write_new(out/'manifest.json', manifest)
    print(json.dumps({'prepared': True, 'manifest_sha256': manifest['sha256'], 'limits': manifest['limits']}), flush=True)


def summary(out, record):
    if record['status'] != 'valid_candidate': return {'status': record['status']}
    samples = read(out/record['samples_path'])
    return {'status': record['status'], 'paired_samples': len(samples),
        'samples_with_body': sum(s['body_attempts'] > 0 for s in samples),
        'body_attempts': sum(s['body_attempts'] for s in samples),
        'positive_samples_with_body': sum(s['body_attempts'] > 0 and s['value'] > 0 for s in samples),
        'fixed_scores': record['fixed_scores'], 'learned_score': record['learned_score'],
        'native_validation_attempts': record['native_validation_attempts'],
        'validation_resource_units': record['validation_resource_units']}


def dispatch(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for path, expected in m['inputs'].items():
        if sha(out/path) != expected: raise ValueError('frozen input drift')
    for path, expected in m['external_inputs'].items():
        if sha(ROOT/path) != expected: raise ValueError('historical input drift')
    published = subprocess.check_output(['git', 'show', 'origin/main:'+(out/'manifest.json').relative_to(ROOT).as_posix()], cwd=ROOT)
    if json.loads(published) != m: raise ValueError('publish protocol before execution')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original, _ = matrix(out, m, m['cases'], 'development/original', None, None, ledger, None)
        seed = read(out/'seed-candidate.json')
        scores = {}
        for label, acquire in (('temporal', temporal_acquire), ('guard_feasible', feasible_acquire)):
            record = acquire(out, m, m['cases'], label, seed['candidate'], ledger, seed['ref'], original, fit=True)
            scores[label] = summary(out, record)
            print(json.dumps({'arm': label, **scores[label]}), flush=True)
        result = {'schema': 'skill-probe-coverage-results-v1', 'status': 'finished',
            'manifest_sha256': m['sha256'], 'scores': scores, 'budget': ledger.summary()}
        write_new(out/'results.json', result)
        print(json.dumps({'status': 'finished', 'consumed': result['budget']['consumed']}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare', action='store_true')
    mode.add_argument('--run', action='store_true')
    args = parser.parse_args()
    (prepare if args.prepare else dispatch)(args.out.resolve())


if __name__ == '__main__': main()
