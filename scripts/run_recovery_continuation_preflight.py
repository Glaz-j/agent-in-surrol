"""Native parity and policy-relative label preflight on two exposed scenes."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_joint import engine
from repro.recovery_joint.compiler import application as base_application
from repro.recovery_continuation.compiler import application
from repro.recovery_continuation.evidence import paired_label
from repro.recovery_search.execution_audit import audit as execution_audit
from repro.recovery_search.engine import physical_parity
from scripts.run_monitor_factorial import FIXED
from scripts.run_recovery_fixed_pool import published
from scripts.run_recovery_refined_body_prefix import verify as verify_prefix, implementation as prefix_implementation
from scripts.report_recovery_joint_pilot import verify_matrix
from scripts.report_monitor_factorial import need

PREFIX = ROOT/'runs/recovery-refined-body-prefix-v1-20261115'
PROOF = ROOT/'results/recovery-refined-body-prefix-v1-20261115/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-continuation-preflight-v1.md'
ARMS = ('native_simple', 'wrapped_simple', 'none_skip', 'none_body', 'simple_skip', 'simple_body')


def implementation():
    paths = [Path(__file__).resolve(), *[ROOT/'repro/recovery_continuation'/name
             for name in ('__init__.py', 'compiler.py', 'evidence.py')]]
    return {'frozen_prefix': prefix_implementation(),
            'continuation_preflight': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def applications(parent, objects, ref):
    base, body = objects['base'], objects['base']['pair']['repair_body']
    result = {'native_simple': base_application(parent, base, ref, body=body,
        candidate_id='continuation_native', fixed_monitor=base['pair']['monitor_expression']),
        'wrapped_simple': application(parent, base, ref, candidate_id='continuation_wrapped')}
    for suffix in ('none', 'simple'):
        for name, replacement in (('skip', None), ('body', body)):
            arm = suffix+'_'+name
            result[arm] = application(parent, base, ref, candidate_id='continuation_'+arm,
                prefix_policy='simple', suffix_policy=suffix, checkpoint=1, body=replacement)
    return result


def prepare(out):
    prefix = verify_prefix(PREFIX)
    proof = read(PROOF)
    if (not proof['complete_valid'] or not proof['audit_valid']
            or proof['manifest_sha256'] != prefix['sha256']
            or proof['terminal_sha256'] != sha(PREFIX/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_refined_body_prefix.py')):
        raise ValueError('completed prefix audit binding required')
    published(PROOF.parent, PROOF.name)
    objects, parent = read(PREFIX/'objects.json'), read(PREFIX/'parents/0.json')
    cases = []
    for seed in (1802, 1803):
        source = [c for c in prefix['cases'] if c['phase'] == 'prefix' and c['program'] == 0 and c['seed'] == seed]
        if len(source) != 1:
            raise ValueError('exact exposed development case required')
        case = copy.deepcopy(source[0])
        case.update(id=f'continuation-p0-s{seed}-mixed', split='diagnostic', phase='diagnostic')
        cases.append(case)
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = applications(parent, objects, ref)
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'objects.json', objects)
    write_new(out/'parents/0.json', parent)
    for arm, app in apps.items():
        write_new(out/'prepared'/f'{arm}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROTOCOL, PROOF, PREFIX/'manifest.json', PREFIX/'results.json', PREFIX/'objects.json', PREFIX/'parents/0.json']
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-continuation-preflight-v1', 'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'arms': list(ARMS), 'ref': ref,
        'limits': {'rollout': 12, 'model_call': 0}, 'budget_owner': 'recovery_continuation_preflight_v1',
        'workers': 2, 'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'Post-hoc semantic preflight on two exposed development scenes. '
                 'No fitting, generated-body gain, transfer or final-test claim; no extension admission.'}))
    print(json.dumps({'prepared': True, 'native_attempts': 12, 'model_calls': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('continuation preflight implementation drift')
    for root, bindings in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in bindings.items():
            if sha(root/rel) != expected:
                raise ValueError('continuation preflight input drift: '+rel)
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        for arm in ARMS:
            engine.matrix(out, m, m['cases'], 'diagnostic/'+arm, {0: read(out/'prepared'/f'{arm}.json')}, FIXED, ledger)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'matrix_sha256': {arm: sha(out/'matrices/diagnostic'/f'{arm}.json') for arm in ARMS}, 'budget': ledger.summary()})


def analyze(out):
    m, terminal = verify(out), read(out/'results.json')
    need(m['arms'] == list(ARMS) and terminal['status'] == 'finished'
         and terminal['manifest_sha256'] == m['sha256'], 'terminal or arm coverage differs')
    execution = execution_audit(out, implementation())
    episodes = {e['path']: e for e in execution['episode_rows']}
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and not budget['unsettled'] and budget['consumed'] == m['limits'], 'attempt accounting differs')
    need(len(episodes) == len(list(out.rglob('*-job.json'))) == 12, 'native coverage differs')
    need(set(terminal['matrix_sha256']) == set(ARMS), 'terminal matrix coverage differs')
    apps = applications(read(out/'parents/0.json'), read(out/'objects.json'), m['ref'])
    matrices, covered = {}, set()
    for arm in ARMS:
        need(apps[arm] == read(out/'prepared'/f'{arm}.json'), 'compiled controller differs')
        need(sha(out/'matrices/diagnostic'/f'{arm}.json') == terminal['matrix_sha256'][arm], 'matrix digest differs')
        matrices[arm] = verify_matrix(out, 'diagnostic/'+arm, m['cases'], {0: apps[arm]}, FIXED, episodes, covered)
    need(covered == set(episodes), 'unaccounted native attempt')
    parity = physical_parity(out, matrices['native_simple'], matrices['wrapped_simple'])
    pairs, by_case = [], {}
    for case in m['cases']:
        cid = case['id']
        by_case[cid] = {}
        for suffix in ('none', 'simple'):
            left, right = suffix+'_skip', suffix+'_body'
            label, reason = paired_label(out, case, apps[left], apps[right], matrices[left][cid], matrices[right][cid])
            pairs.append({'case': cid, 'suffix_policy': suffix, 'sample': label, 'excluded_reason': reason})
            by_case[cid][suffix] = label
    comparisons = []
    for cid, samples in by_case.items():
        a, b = samples['none'], samples['simple']
        if a is None or b is None:
            continue
        need(a['physical_prefix_sha256'] == b['physical_prefix_sha256']
             and a['checkpoint_sha256'] == b['checkpoint_sha256']
             and a['repair_invocations_before'] == b['repair_invocations_before'], 'suffix comparison changed the roll-in state')
        comparisons.append({'case': cid, 'none_value': a['value'], 'simple_value': b['value'],
            'nonpositive_to_positive': a['value'] <= 0 < b['value'],
            'none_outcomes': [a['control_success'], a['probe_success']],
            'simple_outcomes': [b['control_success'], b['probe_success']]})
    summaries = {arm: {'cases': len(rows), 'valid': sum(r['valid'] for r in rows.values()),
        'successes': sum(bool(r['valid'] and r['result']['success']) for r in rows.values()),
        'physical_steps': sum((r['result'] or {}).get('env_steps') or 0 for r in rows.values()),
        'state_queries': sum((r['result'] or {}).get('public_state_queries') or 0 for r in rows.values())}
        for arm, rows in matrices.items()}
    unknown = sum(e['steps'] is None or e['queries'] is None for e in episodes.values())
    return {'schema': 'recovery-continuation-preflight-audit-v1', 'audit_valid': True,
        'complete_valid': parity and not execution['invalid_executions'] and not unknown and all(p['sample'] is not None for p in pairs),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'reference_physical_parity': parity, 'arms': summaries, 'pairs': pairs, 'suffix_comparisons': comparisons,
        'new_native_costs': {'attempts': len(episodes), 'physical_steps': sum(e['steps'] or 0 for e in episodes.values()),
            'state_queries': sum(e['queries'] or 0 for e in episodes.values()), 'invalid_executions': execution['invalid_executions'],
            'unknown_cost_episodes': unknown, 'model_calls': 0}, 'scope': m['scope']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--run', action='store_true')
    action.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('preflight must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        result = analyze(out)
        write_new(args.report, result)
        print(json.dumps({k: result[k] for k in ('complete_valid', 'reference_physical_parity', 'arms', 'suffix_comparisons', 'new_native_costs')}))
        return 0 if result['complete_valid'] else 2
    else:
        prepare(out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
