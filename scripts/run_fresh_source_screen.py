"""Fixed recovery transfer with explicit unsupported-source accounting."""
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
from repro.recovery_native_sources.registry import registered
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from scripts import run_fresh_source_replay as replay
from scripts import compile_fresh_source_controls as compilation
from scripts import run_binding_policy_preflight as binding
from scripts import run_recovery_online_binding as online
from scripts.report_recovery_rebinding_controls import effect

SOURCE = ROOT/'runs/recovery-fresh-source-replay-v1-20261116'
PROOF = ROOT/'results/recovery-fresh-source-replay-v1-20261116/final-audit.json'
INVENTORY = ROOT/'results/recovery-fresh-source-controls-v1-20261116/report.json'
PROTOCOL = ROOT/'docs/recovery-fresh-source-screen-v1.md'
ARMS = ('original', *compilation.ARMS)


def implementation():
    return {'replay': replay.implementation(), 'binding': binding.implementation(),
            'screen': sha(__file__), 'compilation': sha(compilation.__file__),
            'corrected_baseline': sha(ROOT/'repro/recovery_binding_learning/baseline_revision.py')}


def prepare(out):
    prior = replay.verify(SOURCE); proof = verify_seal(read(PROOF)); inventory = verify_seal(read(INVENTORY))
    if not (proof['replay_qualification_passed'] and proof['complete_accounting']
            and proof['manifest_sha256'] == prior['sha256'] and proof['auditor_sha256'] == sha(replay.__file__)
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')):
        raise ValueError('complete original replay qualification required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('qualification evidence changed')
    expected_impl = {'replay': replay.implementation(), 'binding': binding.implementation(),
        'scripts/compile_fresh_source_controls.py': sha(compilation.__file__),
        'repro/recovery_binding_learning/baseline_revision.py': sha(ROOT/'repro/recovery_binding_learning/baseline_revision.py')}
    if inventory['implementation'] != expected_impl or len(inventory['rows']) != 30:
        raise ValueError('complete frozen compiler inventory required')
    for p, h in inventory['inputs'].items():
        if sha(ROOT/p) != h: raise ValueError('compiler input drift')
    expected = {(c['source'], c['task'], a) for c in prior['cases'] for a in compilation.ARMS}
    index = {(r['source'], r['task'], r['arm']): r for r in inventory['rows']}
    if set(index) != expected: raise ValueError('compiler inventory coverage differs')
    cases, apps = [], {a: {} for a in ARMS}
    for original in prior['cases']:
        pid = original['program']; parent = read(SOURCE/'parents'/f'{pid}.json')
        apps['original'][pid] = {'program': parent, 'kind': 'original'}
        for arm in compilation.ARMS:
            row = index[(original['source'], original['task'], arm)]
            if row['parent_sha256'] != parent['sha256']: raise ValueError('compiler parent differs')
            if row['status'] == 'compiled':
                if sha(ROOT/row['path']) != row['sha256']: raise ValueError('compiled application changed')
                apps[arm][pid] = read(ROOT/row['path'])
            else:
                apps[arm][pid] = {'unsupported': True, 'compilation_record': row}
        for condition, delta in (('clean', [0, 0, 0]), ('shift', [.006, .003, 0])):
            cases.append({**original, 'id': original['id']+'-s1804-'+condition, 'seed': 1804,
                          'parameters': {'trigger_step': 6, 'delta_m': delta}})
    count = sum('program' in apps[arm][c['program']] for arm in ARMS for c in cases)
    if count != 62: raise ValueError('expected 62 native attempts; review changed eligibility before execution')
    out.mkdir(parents=True, exist_ok=False)
    for arm, group in apps.items():
        for pid, app in group.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, INVENTORY, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'fresh-source-fixed-recovery-screen-v1',
        'implementation': implementation(), 'cases': cases, 'arms': list(ARMS),
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': count, 'model_call': 0}, 'budget_owner': 'fresh_source_screen_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Fixed-rule new-source development transfer; exposed scene seed; not learned-method admission.'}))
    print(json.dumps({'native_attempts': count, 'case_denominator_per_arm': len(cases)}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS):
        raise ValueError('implementation drift')
    if len(m['cases']) != 12 or m['limits'] != {'rollout': 62, 'model_call': 0}:
        raise ValueError('cohort or budget drift')
    for root, files in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in files.items():
            if sha(root/p) != h: raise ValueError('frozen input drift')
    return m


def run(out):
    m = verify(out)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_native_sources.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for c in m['cases']:
                    app = read(out/'prepared'/arm/f"{c['program']}.json")
                    rows[c['id']] = (engine.execute_one(out, m, c, arm, app['program'], None, ledger)
                        if 'program' in app else {'unsupported': True, 'compilation_record': app['compilation_record']})
                write_new(out/'matrices'/f'{arm}.json', rows)
                hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': hashes, 'budget': ledger.summary()})


def audit(out, dest):
    m = verify(out); terminal = read(out/'results.json')
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification):
        snapshot = execution_audit.audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['manifest_sha256'] != m['sha256'] or terminal['status'] != 'finished'
            or terminal['budget'] != budget or budget['unsettled'] or budget['consumed'] != m['limits']):
        raise ValueError('incomplete terminal accounting')
    records, summaries, covered = [], {}, set()
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path)
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('matrix coverage changed')
        summary = {'denominator': 12, 'unsupported': 0, 'attempted': 0, 'invalid': 0,
                   'successes': 0, 'steps': 0, 'queries': 0}
        for c in m['cases']:
            cid = c['id']; app = read(out/'prepared'/arm/f"{c['program']}.json"); row = rows[cid]
            if 'program' not in app:
                if row != {'unsupported': True, 'compilation_record': app['compilation_record']}:
                    raise ValueError('unsupported source was substituted')
                summary['unsupported'] += 1
                continue
            directory = out/arm/cid; job = read(directory.parent/(cid+'-job.json'))
            r = read(directory/'result.json') if (directory/'result.json').exists() else None
            expected = {'id': arm+'/'+cid, 'seed': c['seed'],
                'condition': specification(c['parameters'], app['program']['task'], app['program']['max_episode_steps'])['condition']}
            if (job['program'] != app['program'] or job['case'] != expected or job['policy'] is not None
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != r
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('native matrix/request differs')
            decisions, injection, initial = None, None, None
            if row['valid']:
                reference = read(out/'original'/cid/'result.json')
                initial = all(r[k] == reference[k] for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                injection = effect(directory, r, c)
                if arm != 'original':
                    decisions = (binding.decisions(directory, app) if 'binding_policy' in app
                                 else online.decisions(directory, app, app['program']['max_episode_steps']))
            records.append({'arm': arm, 'case': cid, 'valid': row['valid'],
                'success': bool(row['valid'] and r['success']), 'same_initial': initial,
                'decisions': decisions, 'injection': injection})
            summary['attempted'] += 1; summary['invalid'] += int(not row['valid'])
            summary['successes'] += int(bool(row['valid'] and r['success']))
            summary['steps'] += (r.get('env_steps') or 0) if r else 0
            summary['queries'] += (r.get('public_state_queries') or 0) if r else 0
            covered.add(arm+'/'+cid)
        summaries[arm] = summary
    if (len(covered) != 62 or covered != {r['path'] for r in snapshot['episode_rows']}
            or len(list(out.rglob('*-job.json'))) != 62): raise ValueError('unaccounted attempt')
    valid = snapshot['invalid_executions'] == 0
    sound = valid and all(r['same_initial'] and r['injection']['verified'] for r in records)
    index = {(r['arm'], r['case']): r for r in records}; comparisons = {}
    for arm in ARMS[1:]:
        comparisons[arm] = {}
        for reference in ('original', 'none'):
            common = [c['id'] for c in m['cases'] if (arm, c['id']) in index and (reference, c['id']) in index]
            gains = [cid for cid in common if index[(arm, cid)]['success'] and not index[(reference, cid)]['success']]
            losses = [cid for cid in common if index[(reference, cid)]['success'] and not index[(arm, cid)]['success']]
            comparisons[arm][reference] = {'paired_cases': len(common), 'gains': gains, 'regressions': losses,
                'clean_regressions': [cid for cid in losses if cid.endswith('-clean')],
                'all_pairs_valid': all(index[(a, cid)]['valid'] for cid in common for a in (arm, reference))}
    report = seal({'schema': 'fresh-source-fixed-recovery-screen-audit-v1',
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'complete_accounting': True, 'complete_valid': valid, 'comparison_valid': bool(sound),
        'summaries': summaries, 'comparisons': comparisons, 'records': records, 'execution_snapshot': snapshot,
        'costs': {'native_attempts': 62, 'model_calls': 0,
                  'known_steps': sum(s['steps'] for s in summaries.values()),
                  'known_queries': sum(s['queries'] for s in summaries.values()),
                  'unknown_step_attempts': sum(r['steps'] is None for r in snapshot['episode_rows'])},
        'scope': m['scope'], 'learned_method_admitted': False,
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('complete_valid', 'comparison_valid', 'summaries', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    args = p.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
