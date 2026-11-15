"""All-candidate native screen with strict runtime and complete-case gates."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_gripper_fault.scenarios import specification, transformed_action
from repro.recovery_search import engine, execution_audit
from repro.recovery_joint_state.compact import logged
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_grasp_recovery_refinement_v2 as generation
from scripts import run_gripper_fault_controls as controls
from scripts import run_binding_policy_preflight as binding
from scripts import run_fresh_source_replay as replay

SOURCE = ROOT/'runs/recovery-grasp-refinement-v2-20261116'
PROOF = ROOT/'results/recovery-grasp-refinement-v2-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-grasp-refinement-v2.md'
ARMS = {f'{branch}-{i}-{gate}': {'branch': branch, 'candidate_index': i, 'gate': gate}
        for branch in generation.BRANCHES for i in range(2) for gate in generation.GATES}


def implementation():
    return {'generation': generation.implementation(), 'screen': sha(__file__),
            'analysis': sha(ROOT/'repro/recovery_grasp_screen/analysis.py')}


def prerequisite():
    m = generation.verify(SOURCE); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(generation.__file__)):
        raise ValueError('complete two-request generation audit required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('generation evidence drift')
    generation.dataset()
    return m, proof


def prepare(out):
    prior, proof = prerequisite(); apps = {}
    index = {(r['branch'], r['candidate_index'], r['gate'], r['program']): r for r in proof['compilations']}
    for arm, spec in ARMS.items():
        request_result = read(SOURCE/'proposals'/spec['branch']/'result.json')
        for pid in sorted({c['program'] for c in prior['cases']}):
            if request_result['status'] != 'valid_proposal':
                app = {'unsupported': True, 'reason': 'proposal_not_accepted', 'proposal_status': request_result['status']}
            else:
                row = index[(spec['branch'], spec['candidate_index'], spec['gate'], pid)]
                if row['status'] != 'compiled': app = {'unsupported': True, 'reason': 'compilation_rejected', 'compilation_record': row}
                else:
                    app = read(SOURCE/row['application_path'])
                    if digest(app) != row['application_digest']: raise ValueError('compiled application drift')
            apps[(arm, pid)] = app
    count = sum('program' in apps[(a, c['program'])] for a in ARMS for c in prior['cases'])
    if len(prior['cases']) != 6 or not 0 <= count <= 48: raise ValueError('full 48-slot schedule required')
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json', generation.PROOF]
    write_new(out/'manifest.json', seal({'schema': 'grasp-refinement-full-screen-v1',
        'implementation': implementation(), 'cases': prior['cases'], 'arms': list(ARMS), 'arm_definitions': ARMS,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': count, 'model_call': 0}, 'budget_owner': 'grasp_refinement_full_screen_v1',
        'planned_slots': 48, 'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Complete exposed six-case screen, all four proposed bodies and both applicability variants; transfer and independent search remain separate.'}))
    print(json.dumps({'native_attempts': count, 'planned_slots': 48, 'unsupported_slots': 48-count}), flush=True)


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['arms'] != list(ARMS) or m['arm_definitions'] != ARMS
            or m['cases'] != read(SOURCE/'manifest.json')['cases'] or m['planned_slots'] != 48):
        raise ValueError('implementation or complete schedule drift')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in paths.items():
            if sha(root/p) != h: raise ValueError('frozen input drift')
    count = sum('program' in read(out/'prepared'/a/f"{c['program']}.json") for a in ARMS for c in m['cases'])
    if m['limits'] != {'rollout': count, 'model_call': 0}: raise ValueError('native budget differs from eligibility')
    return m


def run(out):
    m = verify(out)
    generation.published(out, 'manifest.json')
    generation.published(PROOF.parent, PROOF.name)
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected worker')
            return original([*command[:2], 'repro.recovery_gripper_fault.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with registered(replay.MAPPING), patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for c in m['cases']:
                    app = read(out/'prepared'/arm/f"{c['program']}.json")
                    rows[c['id']] = (engine.execute_one(out, m, c, arm, app['program'], None, ledger)
                                     if 'program' in app else app)
                write_new(out/'matrices'/f'{arm}.json', rows); hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                     'matrices': hashes, 'budget': ledger.summary()})


def runtime_errors(directory):
    errors = []
    for filename in ('public_trace.json', 'native_runtime/messages.json'):
        if not (directory/filename).exists(): errors.append({'stage': 'missing_evidence', 'file': filename})
    if errors: return errors
    for i, call in enumerate(read(directory/'public_trace.json')):
        if 'exception_type' in call:
            errors.append({'stage': 'primitive', 'index': i, 'name': call['name'], 'exception_type': call['exception_type']})
    for i, message in enumerate(read(directory/'native_runtime/messages.json')):
        if message.get('role') != 'tool': continue
        try: rejected = json.loads(message['content']).get('ok') is False
        except (ValueError, TypeError, AttributeError): rejected = True
        if rejected: errors.append({'stage': 'tool_response', 'message_index': i})
    return errors


def baseline_rows(root, arm, cases):
    matrix = read(root/'matrices'/f'{arm}.json')
    return {c['id']: {'valid': matrix[c['id']]['valid'], 'success': matrix[c['id']]['result']['success'],
                     'steps': matrix[c['id']]['result']['env_steps'], 'queries': matrix[c['id']]['result']['public_state_queries']}
            for c in cases}


def audit(out, dest):
    m = verify(out); _, generation_proof = prerequisite()
    with registered(replay.MAPPING), patch.object(execution_audit, 'specification', specification), \
            patch.object(execution_audit, 'transformed_action', transformed_action):
        snapshot = execution_audit.audit(out, implementation())
    terminal = read(out/'results.json'); budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != budget or budget['unsettled'] or budget['consumed'] != m['limits']):
        raise ValueError('complete terminal budget required')
    records, summaries, covered, tables = [], {}, set(), {}
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'; rows = read(path); table = {}
        if sha(path) != terminal['matrices'][arm] or set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('matrix case coverage differs')
        for c in m['cases']:
            cid = c['id']; row = rows[cid]; app = read(out/'prepared'/arm/f"{c['program']}.json")
            if 'program' not in app:
                if row != app: raise ValueError('unsupported proposal was substituted')
                records.append({'arm': arm, 'case': cid, 'supported': False, 'reason': app})
                table[cid] = {'valid': False, 'success': False, 'steps': None, 'queries': None}
                continue
            directory = out/arm/cid; job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            if (job['program'] != app['program'] or job['policy'] is not None or job['case']['seed'] != c['seed']
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']
                    or row['result_path'] != f'{arm}/{cid}/result.json'):
                raise ValueError('planned source/application/request differs')
            errors = runtime_errors(directory); checks = {'transport_valid': row['valid']}; decisions = observed = None; repairs = []
            if row['valid']:
                observed = controls.fault_evidence(directory, result, c)
                original = read(controls.SOURCE/'original'/cid/'result.json')
                checks['same_initial'] = all(result[k] == original[k] for k in ('initial_scene_sha256', 'initial_observation_sha256'))
                if c['parameters']['enabled']:
                    actions = read(directory/'actions.json'); clean_path = out/arm/(c['reference_case']+'-clean')/'actions.json'
                    clean = read(clean_path) if clean_path.exists() else []; start = c['parameters']['start']
                    checks['pre_fault_prefix'] = actions[:start] == clean[:start]
                    checks['first_fault_request'] = (len(actions) <= start or len(clean) <= start
                        or actions[start]['requested'] == clean[start]['requested'])
                if not errors:
                    try:
                        decisions = binding.decisions(directory, app)
                        repairs = [e for e in logged(directory, 'MONITOR_EVENT') if e['repaired']]
                        checks['repair_budget'] = len(repairs) <= 2 and all(0 <= e['repair_steps'] <= 14 for e in repairs)
                    except (ValueError, KeyError, TypeError) as exc:
                        errors.append({'stage': 'runtime_decision_replay', 'exception_type': type(exc).__name__})
            checks['program_execution_valid'] = not errors
            valid = bool(all(checks.values())); actual = result.get('success') if result else None
            table[cid] = {'valid': valid, 'success': bool(valid and actual),
                          'steps': result.get('env_steps') if result else None,
                          'queries': result.get('public_state_queries') if result else None}
            records.append({'arm': arm, 'case': cid, 'supported': True, 'qualified': valid, 'checks': checks,
                            'actual_environment_success': actual, 'qualified_success': bool(valid and actual),
                            'runtime_errors': errors, 'decisions': decisions, 'repairs': repairs, 'fault': observed,
                            'steps': table[cid]['steps'], 'queries': table[cid]['queries']})
            covered.add(arm+'/'+cid)
        tables[arm] = table
        group = [r for r in records if r['arm'] == arm]; executed = [r for r in group if r['supported']]
        summaries[arm] = {'denominator': 6, 'unsupported': 6-len(executed), 'attempted': len(executed),
            'invalid_programs': sum(not r['qualified'] for r in executed),
            'successes': sum(r['success'] for r in table.values()),
            'clean_successes': sum(r['success'] for c, r in table.items() if c.endswith('-clean')),
            'fault_successes': sum(r['success'] for c, r in table.items() if c.endswith('-fault')),
            'steps': sum(r['steps'] or 0 for r in table.values()), 'queries': sum(r['queries'] or 0 for r in table.values())}
    if (len(covered) != m['limits']['rollout'] or covered != {r['path'] for r in snapshot['episode_rows']}
            or len(list(out.rglob('*-job.json'))) != len(covered) or len(records) != 48):
        raise ValueError('unaccounted native attempt or missing planned slot')
    baselines = {'xy': baseline_rows(generation.FIXED, 'xy', m['cases']),
                 'regrasp_xy': baseline_rows(generation.SOURCE, 'regrasp_xy', m['cases'])}
    comparisons = {arm: {b: compare(table, values) for b, values in baselines.items()} for arm, table in tables.items()}
    ablations = {f'{branch}-{i}': compare(tables[f'{branch}-{i}-generated'], tables[f'{branch}-{i}-fixed'])
                 for branch in generation.BRANCHES for i in range(2)}
    report = seal({'schema': 'grasp-refinement-full-screen-audit-v1', 'complete_accounting': True,
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'records': records, 'summaries': summaries, 'comparisons': comparisons, 'predicate_ablations': ablations,
        'transfer_candidates': [a for a in ARMS if comparisons[a]['regrasp_xy']['transfer_screen_warranted']],
        'snapshot': snapshot, 'costs': {'native_attempts': len(covered), 'model_calls': 0,
            'known_steps': sum(s['steps'] for s in summaries.values()), 'known_queries': sum(s['queries'] for s in summaries.values()),
            'unknown_step_attempts': sum(r['steps'] is None for r in snapshot['episode_rows']),
            'unknown_query_attempts': sum(r['queries'] is None for r in snapshot['episode_rows'])},
        'inherited_generation_calls': generation_proof['generation_audit']['model_attempts_verified'],
        'inherited_generation_tokens': generation_proof['generation_audit']['known_tokens'],
        'inherited_first_iteration_costs': generation_proof['inherited_costs'],
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('complete_accounting', 'summaries', 'transfer_candidates', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())


if __name__ == '__main__': main()
