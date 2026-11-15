"""Acquire four matched continuations for each eligible new-source binding."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.recovery_native_sources.registry import registered
from repro.recovery_binding_interventions.compiler import application, decisions, OPERATIONS
from repro.recovery_binding_learning.context import features
from repro.recovery_joint_state.compact import logged
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import execution_audit
from scripts import run_fresh_source_screen as screen
from scripts import analyze_fresh_source_screen as behavior
from scripts import compile_fresh_source_controls as compilation
from scripts.run_recovery_refresh_probe_preflight import parity, semantic_trace

SOURCE = ROOT/'runs/recovery-fresh-source-screen-v1-20261116'
PROOF = ROOT/'results/recovery-fresh-source-screen-v1-20261116/final-audit.json'
ANALYSIS = ROOT/'results/recovery-fresh-source-screen-v1-20261116/behavior-analysis.json'
PROTOCOL = ROOT/'docs/recovery-binding-interventions-v1.md'


def implementation():
    return {'screen': screen.implementation(),
            'probe': {p.relative_to(ROOT).as_posix(): sha(p) for p in
                      [Path(__file__), *sorted((ROOT/'repro/recovery_binding_interventions').glob('*.py'))]},
            'behavior_analysis': sha(behavior.__file__)}


def eligibility():
    m = screen.verify(SOURCE); proof = verify_seal(read(PROOF)); analysis = verify_seal(read(ANALYSIS))
    if not (proof['complete_valid'] and proof['comparison_valid'] and proof['complete_accounting']
            and proof['manifest_sha256'] == m['sha256'] and proof['terminal_sha256'] == sha(SOURCE/'results.json')
            and proof['auditor_sha256'] == sha(screen.__file__)
            and analysis['primary_audit_sha256'] == sha(PROOF)
            and analysis['implementation_sha256'] == sha(behavior.__file__)):
        raise ValueError('completed screen and behavior evidence required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('screen evidence changed')
    pairs = {(r['case'], r['right']): r for r in analysis['comparisons']
             if r['left'] == 'none' and r['right'] in ('partial', 'full')}
    inventory = []; selected = []
    for c in m['cases']:
        row = {'case': c['id'], 'source': c['source'], 'task': c['task'], 'allocations': [], 'comparators': []}
        seen = set()
        for comparator in ('partial', 'full'):
            evidence = {'comparator': comparator, 'status': 'ineligible'}
            pair = pairs.get((c['id'], comparator)); change = pair['first_numeric_write_difference'] if pair else None
            if pair is None: evidence['reason'] = 'unsupported_control'
            elif change is None: evidence['reason'] = 'no_numeric_write_difference'
            elif not (change['same_before_and_fresh'] and change['same_physical_prefix']):
                evidence['reason'] = 'unmatched_pre_intervention_state'
            if 'reason' in evidence:
                row['comparators'].append(evidence)
                continue
            app = read(SOURCE/'prepared/none'/f"{c['program']}.json")
            block = next(b for b in app['binding_policy']['blocks'] if b['statement'] == change['statement'])
            directory = SOURCE/'none'/c['id']
            snap = next(e for e in logged(directory, 'MEMORY_PATCH_EVENT') if e['statement'] == change['statement'])
            step = change['steps'][0]; trace = semantic_trace(directory)
            motion_indices = [i for i, e in enumerate(trace) if e['name'] in ('move_to', 'move_to_both')
                              and e['before'][0]['step'] == step]
            inputs = features(block['context'], snap['before'], snap['fresh'], step=step,
                horizon=app['program']['max_episode_steps'], scale=trace[0]['returned']['state']['world_scale'], used=0)
            candidates = [i for i, name in enumerate(block['context']['private_roots']) if name in change['changed_roots']]
            if step >= app['program']['max_episode_steps']: evidence['reason'] = 'no_remaining_horizon'
            elif len(motion_indices) != 1: evidence['reason'] = 'ambiguous_motion_clock'
            elif not candidates: evidence['reason'] = 'no_changed_binding'
            else:
                index = motion_indices[0]
                evidence.update(status='eligible', binding_indices=candidates)
                for binding_index in candidates:
                    key = (change['statement'], binding_index)
                    if key in seen: continue
                    seen.add(key)
                    kind = inputs['bindings'][binding_index]['kind']
                    allocation = {'statement': change['statement'], 'binding_index': binding_index, 'step': step,
                        'kind': kind, 'operations': list(OPERATIONS) if kind == 'vector3' else ['keep', 'refresh'],
                        'input': inputs, 'input_sha256': digest(inputs), 'public_prefix_length': index,
                        'public_prefix_sha256': digest(trace[:index]),
                        'physical_prefix_sha256': digest(read(directory/'actions.json')[:step]),
                        'prefix_queries': sum(e['name'] == 'view_env_state' for e in trace[:index])}
                    row['allocations'].append(allocation)
                    selected.append({'case': c, 'allocation': allocation})
            row['comparators'].append(evidence)
        row['status'] = 'eligible' if row['allocations'] else 'ineligible'
        inventory.append(row)
    return inventory, selected


def prepare(out):
    inventory, selected = eligibility()
    if not selected: raise ValueError('no matched binding interventions; do not manufacture a case')
    base = read(compilation.BASE); ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps, cases = {}, []
    with registered(screen.replay.MAPPING):
        for pid, item in enumerate(selected):
            c = item['case']; allocation = item['allocation']
            parent = read(SOURCE/'prepared/original'/f"{c['program']}.json")['program']
            cases.append({**c, 'id': c['id']+f"-site{allocation['statement']}-b{allocation['binding_index']}",
                          'reference_case': c['id'], 'source_program': c['program'], 'program': pid, 'allocation': allocation})
            for operation in OPERATIONS:
                apps[operation, pid] = (application(parent, base, ref,
                    statement=allocation['statement'], binding_index=allocation['binding_index'], operation=operation)
                    if operation in allocation['operations'] else {'unsupported': True, 'compilation_record': {
                        'reason': 'coordinate_operation_requires_vector3', 'operation': operation, 'kind': allocation['kind']}})
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'eligibility.json', inventory)
    for (operation, pid), app in apps.items(): write_new(out/'prepared'/operation/f'{pid}.json', app)
    external = [PROOF, ANALYSIS, PROTOCOL, compilation.BASE, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'single-binding-continuation-dataset-v1',
        'implementation': implementation(), 'cases': cases, 'arms': list(OPERATIONS),
        'source_case_denominator': 12, 'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': sum(len(c['allocation']['operations']) for c in cases), 'model_call': 0}, 'budget_owner': 'single_binding_continuations_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Controlled development continuations; source/site allocation is not a deployable recovery rule.'}))
    print(json.dumps({'binding_allocations': len(cases), 'source_case_denominator': 12,
                      'native_attempts': sum(len(c['allocation']['operations']) for c in cases)}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(OPERATIONS): raise ValueError('implementation changed')
    if m['limits'] != {'rollout': sum(len(c['allocation']['operations']) for c in m['cases']), 'model_call': 0}:
        raise ValueError('allocation changed')
    for root, files in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in files.items():
            if sha(root/p) != h: raise ValueError('frozen evidence changed')
    return m


def run(out):
    with patch.object(screen, 'verify', verify), patch.object(screen, 'ARMS', OPERATIONS): screen.run(out)


def audit(out, dest):
    m = verify(out); terminal = read(out/'results.json')
    inventory, selected = eligibility()
    if inventory != read(out/'eligibility.json') or [v['case']['id'] for v in selected] != [c['reference_case'] for c in m['cases']]:
        raise ValueError('eligibility does not reconstruct')
    for c, selection in zip(m['cases'], selected):
        if c['allocation'] != selection['allocation']: raise ValueError('experimental site changed')
    with registered(screen.replay.MAPPING), patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != budget or budget['unsettled'] or budget['consumed'] != m['limits']):
        raise ValueError('complete attempt accounting required')
    records = []; covered = set()
    for operation in OPERATIONS:
        path = out/'matrices'/f'{operation}.json'; rows = read(path)
        if sha(path) != terminal['matrices'][operation] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('matrix coverage differs')
        for c in m['cases']:
            cid = c['id']; directory = out/operation/cid; row = rows[cid]
            app = read(out/'prepared'/operation/f"{c['program']}.json")
            if operation not in c['allocation']['operations']:
                if 'program' in app or row != {'unsupported': True, 'compilation_record': app['compilation_record']}:
                    raise ValueError('inapplicable coordinate operation was executed or substituted')
                continue
            job = read(directory.parent/(cid+'-job.json')); allocation = c['allocation']
            r = read(directory/'result.json') if (directory/'result.json').exists() else None
            expected = {'id': operation+'/'+cid, 'seed': c['seed'],
                'condition': specification(c['parameters'], app['program']['task'], app['program']['max_episode_steps'])['condition']}
            if (job['program'] != app['program'] or job['case'] != expected or job['policy'] is not None
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != r
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']):
                raise ValueError('native request or receipt differs')
            checks = {}; replay = None
            if row['valid']:
                replay = decisions(directory, app); chosen = [v for v in replay if v['statement'] == allocation['statement']]
                reference = SOURCE/'none'/c['reference_case']; original = read(reference/'result.json')
                trace = semantic_trace(directory)
                checks = {'same_initial': all(r[k] == original[k] for k in ('initial_scene_sha256', 'initial_observation_sha256')),
                    'target_reached_once': len(chosen) == 1,
                    'matched_physical_prefix': digest(read(directory/'actions.json')[:allocation['step']]) == allocation['physical_prefix_sha256'],
                    'matched_public_prefix': digest(trace[:allocation['public_prefix_length']]) == allocation['public_prefix_sha256'],
                    'matched_policy_input': len(chosen) == 1 and chosen[0]['input_sha256'] == allocation['input_sha256'],
                    'matched_clock': len(chosen) == 1 and chosen[0]['step'] == allocation['step'],
                    'keep_complete_parity': parity(directory, reference) if operation == 'keep' else True}
            records.append({'operation': operation, 'case': cid, 'valid': row['valid'], 'checks': checks,
                'paired_label_valid': bool(row['valid'] and all(checks.values())),
                'success': bool(row['valid'] and r['success']), 'steps': r.get('env_steps') if r else None,
                'queries': r.get('public_state_queries') if r else None,
                'remaining_steps': r['env_steps']-allocation['step'] if row['valid'] else None,
                'remaining_queries': r['public_state_queries']-allocation['prefix_queries'] if row['valid'] else None,
                'decisions': replay})
            covered.add(operation+'/'+cid)
    if covered != {r['path'] for r in execution['episode_rows']} or len(covered) != m['limits']['rollout']:
        raise ValueError('unaccounted attempt')
    groups = [{'case': c['id'], 'input': c['allocation']['input'], 'binding_index': c['allocation']['binding_index'],
               'branches': [r for r in records if r['case'] == c['id']],
               'usable': all(r['paired_label_valid'] for r in records if r['case'] == c['id'])} for c in m['cases']]
    report = seal({'schema': 'single-binding-continuation-audit-v1', 'complete_accounting': True,
        'complete_valid': execution['invalid_executions'] == 0, 'paired_dataset_valid': all(g['usable'] for g in groups),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'source_case_denominator': 12, 'eligible_cases': len({c['reference_case'] for c in m['cases']}),
        'binding_allocations': len(m['cases']), 'groups': groups, 'execution_snapshot': execution,
        'costs': {'native_attempts': len(covered), 'model_calls': 0,
                  'known_steps': sum(r['steps'] or 0 for r in records), 'known_queries': sum(r['queries'] or 0 for r in records),
                  'unknown_step_attempts': sum(r['steps'] is None for r in records),
                  'unknown_query_attempts': sum(r['queries'] is None for r in records)},
        'scope': m['scope'], 'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('complete_valid', 'paired_dataset_valid', 'eligible_cases', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    args = p.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
