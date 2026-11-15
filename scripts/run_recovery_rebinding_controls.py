"""Compare fixed source-binding refresh controls before another code search."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_search import engine
from repro.monitor_learning.learning import runtime_valid
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_rebinding.compiler import application
from repro.recovery_joint.compiler import application as historical_application
from scripts import run_recovery_disturbance_preflight as preflight
from scripts.run_recovery_fixed_pool import published

PREFLIGHT = ROOT/'runs/recovery-disturbance-preflight-v1-20261116'
PROOF = ROOT/'results/recovery-disturbance-preflight-v1-20261116/final-audit.json'
SOURCE = ROOT/'runs/recovery-policy-learning-v1-20261116'
PROTOCOL = ROOT/'docs/recovery-rebinding-controls-v1.md'
CONTROLS = {'instrumented': ('none', False), 'simple': ('none', True),
            'refresh_all': ('all', False), 'refresh_open': ('open_jaw', False),
            'refresh_open_simple': ('open_jaw', True)}
ARMS = (*CONTROLS, 'historical')
FIXED = {'kind': 'fixed', 'action': 'check', 'max_model_calls': 0}


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'scripts/report_recovery_rebinding_controls.py',
             *[ROOT/'repro/recovery_rebinding'/name for name in ('__init__.py', 'compiler.py', 'episode.py')]]
    return {'physical_preflight': preflight.implementation(),
            'controls': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def compile_applications(parents, base, ref):
    result = {arm: {str(pid): application(parent, base['pair'], ref, mode=mode, endpoint=endpoint)
                    for pid, parent in parents.items()} for arm, (mode, endpoint) in CONTROLS.items()}
    result['historical'] = {str(pid): historical_application(parent, base, ref,
        body=base['pair']['repair_body'], candidate_id='binding_historical',
        fixed_monitor=base['pair']['monitor_expression']) for pid, parent in parents.items()}
    return result


def prepare(out):
    prior = preflight.verify(PREFLIGHT)
    proof = read(PROOF)
    if (not proof['audit_valid'] or not proof['complete_valid'] or not proof['physical_preflight_passed']
            or proof['manifest_sha256'] != prior['sha256'] or proof['terminal_sha256'] != sha(PREFLIGHT/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/run_recovery_disturbance_preflight.py')):
        raise ValueError('audited physical adapter required')
    published(PROOF.parent, PROOF.name)
    parents = {pid: read(PREFLIGHT/'parents'/f'{pid}.json') for pid in range(3)}
    base = read(SOURCE/'objects.json')['base']
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = compile_applications(parents, base, ref)
    cases = [{**c, 'id': c['id']+'-'+condition, 'reference_id': c['id'], 'condition_group': condition,
              'parameters': preflight.ARMS['zero' if condition == 'clean' else 'shift']}
             for c in prior['cases'] for condition in ('clean', 'shift')]
    references = {c['id']: {'arm': 'zero' if c['condition_group'] == 'clean' else 'shift', 'case': c['reference_id']}
                  for c in cases}
    external = [PROTOCOL, PROOF, PREFLIGHT/'manifest.json', PREFLIGHT/'results.json',
                PREFLIGHT/'matrices/zero.json', PREFLIGHT/'matrices/shift.json', SOURCE/'objects.json']
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'base.json', base)
    write_new(out/'references.json', references)
    for pid, parent in parents.items(): write_new(out/'parents'/f'{pid}.json', parent)
    for arm, per_program in apps.items():
        for pid, app in per_program.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    write_new(out/'manifest.json', seal({'schema': 'recovery-rebinding-controls-v1',
        'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': list(ARMS), 'ref': ref,
        'limits': {'rollout': len(cases)*len(ARMS), 'model_call': 0},
        'budget_owner': 'recovery_rebinding_controls_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Exposed development scenes and fixed hand-specified controls; no model-generated new repair, fitted policy or held-out transfer.'}))


def verify(out, *, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS): raise ValueError('control implementation drift')
    for rel, expected in m['inputs'].items():
        if sha(out/rel) != expected: raise ValueError('prepared input changed')
    for rel, expected in m['external_inputs'].items():
        if sha(ROOT/rel) != expected: raise ValueError('external input changed')
    if reconstruct:
        parents = {pid: read(out/'parents'/f'{pid}.json') for pid in range(3)}
        apps = compile_applications(parents, read(out/'base.json'), m['ref'])
        for arm, per_program in apps.items():
            for pid, app in per_program.items():
                if digest(read(out/'prepared'/arm/f'{pid}.json')) != digest(json.loads(json.dumps(app, allow_nan=False))):
                    raise ValueError('source compilation differs')
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original_run_process = engine.run_process
        def controlled_process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected native child')
            return original_run_process([*command[:2], 'repro.recovery_rebinding.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', controlled_process):
            for arm in m['arms']:
                rows = {}
                for case in m['cases']:
                    app = read(out/'prepared'/arm/f"{case['program']}.json")
                    rows[case['id']] = engine.execute_one(out, m, case, arm, app['program'],
                                                          FIXED if arm == 'historical' else None, ledger)
                path = out/'matrices'/f'{arm}.json'
                write_new(path, rows)
                hashes[arm] = sha(path)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'matrices': hashes, 'budget': ledger.summary()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('run must be under runs')
    run(out) if args.run else prepare(out)


if __name__ == '__main__':
    main()
