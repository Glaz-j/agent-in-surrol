"""Freeze and run the six-arm joint program/physical recovery diagnostic."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine
from repro.recovery_joint_state import study
from scripts import run_recovery_memory_preflight as memory
from scripts.run_recovery_refresh_probe_preflight import parity
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-memory-preflight-v1-20261116'
PROOF = ROOT/'results/recovery-memory-preflight-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-joint-state-diagnostic-v1.md'


def implementation():
    paths = [Path(__file__), ROOT/'scripts/report_recovery_joint_state.py',
             ROOT/'repro/recovery_joint_state/__init__.py', ROOT/'repro/recovery_joint_state/compiler.py',
             ROOT/'repro/recovery_joint_state/study.py', ROOT/'repro/recovery_refresh_learning/compiler.py',
             ROOT/'scripts/run_recovery_refresh_probe_preflight.py']
    return {'memory': memory.implementation(), 'joint_state': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def prepare(out):
    prior = memory.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if not (proof['preflight_passed'] and proof['manifest_sha256'] == prior['sha256']
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')
            and proof['auditor_sha256'] == sha(ROOT/'scripts/run_recovery_memory_preflight.py')):
        raise ValueError('complete native binding validation required')
    published(PROOF.parent, PROOF.name)
    controls = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
    cases = read(controls/'manifest.json')['cases']
    if len(cases) != 12 or {c['seed'] for c in cases} != {1802, 1803}: raise ValueError('fixed exposed cohort required')
    parents = {i: read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    base = read(SOURCE/'base.json')
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {arm: {i: study.reference_app(p, base, ref, arm) for i,p in parents.items()}
            for arm in ('plain', 'references')}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'base.json', base)
    for i,p in parents.items(): write_new(out/'parents'/f'{i}.json', p)
    for arm,group in apps.items():
        for i,app in group.items(): write_new(out/'prepared'/arm/f'{i}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json', controls/'manifest.json']
    write_new(out/'manifest.json', seal({'schema': 'joint-state-diagnostic-v1', 'implementation': implementation(),
        'inputs': inputs, 'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': list(study.ARMS), 'ref': ref, 'threshold_m': .001,
        'limits': {'rollout': 96, 'model_call': 0}, 'budget_owner': 'joint_state_diagnostic_v1',
        'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Exposed-program fixed-mask six-arm causal diagnostic; no learned algorithm or transfer claim.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(study.ARMS) or m['threshold_m'] != .001:
        raise ValueError('frozen implementation or selection changed')
    for root, files in ((out,m['inputs']), (ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p) != h: raise ValueError('frozen input changed')
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(3)}
    base = read(out/'base.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_rebinding.episode', *command[3:]], *args, **kwargs)
        matrices, hashes = {}, {}
        with patch.object(engine, 'run_process', process), patch.object(engine, 'specification', specification):
            for arm in ('plain', 'references'):
                rows = {}
                for case in m['cases']:
                    app = read(out/'prepared'/arm/f"{case['program']}.json")
                    rows[case['id']] = engine.execute_one(out, m, case, arm, app['program'], None, ledger)
                matrices[arm] = rows
                write_new(out/'matrices'/f'{arm}.json', rows)
                hashes[arm] = sha(out/'matrices'/f'{arm}.json')
            checks = {c['id']: bool(matrices['plain'][c['id']]['valid'] and matrices['references'][c['id']]['valid']
                      and parity(out/'plain'/c['id'], out/'references'/c['id'])) for c in m['cases']}
            write_new(out/'reference-parity.json', checks)
            passed = all(checks.values())
            if passed:
                selections = {c['id']: study.choose(out/'references'/c['id'], parents[c['program']], m['threshold_m']) for c in m['cases']}
                write_new(out/'probe-plan.json', seal({'selections': selections, 'reference_matrix_sha256': hashes['references']}))
                cache = {}
                for arm in study.ARMS:
                    for c in m['cases']:
                        selected = selections[c['id']]['selected']
                        if selected is None: continue
                        key = (c['program'], selected['site']['statement'], arm)
                        if key not in cache: cache[key] = study.probe_app(parents[c['program']], base, m['ref'], selected, arm)
                        write_new(out/'prepared'/arm/(c['id']+'.json'), cache[key])
                for arm in study.ARMS:
                    rows = {}
                    for case in m['cases']:
                        if selections[case['id']]['selected'] is None: continue
                        app = read(out/'prepared'/arm/(case['id']+'.json'))
                        rows[case['id']] = engine.execute_one(out, m, case, arm, app['program'], None, ledger)
                    write_new(out/'matrices'/f'{arm}.json', rows)
                    hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished' if passed else 'reference_parity_failed',
            'manifest_sha256': m['sha256'], 'matrices': hashes,
            'reference_parity_sha256': sha(out/'reference-parity.json'),
            'probe_plan_sha256': sha(out/'probe-plan.json') if passed else None, 'budget': ledger.summary()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--run', action='store_true')
    args = p.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('repository run required')
    if args.run: run(out)
    else: prepare(out)


if __name__ == '__main__': main()
