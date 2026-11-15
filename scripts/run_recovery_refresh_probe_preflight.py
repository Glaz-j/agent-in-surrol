"""Native parity and paired-intervention validation above fixed refresh."""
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
from repro.recovery_refresh_learning.compiler import application
from repro.recovery_joint.compiler import body_digest
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from scripts import run_recovery_rebinding_controls as previous
from scripts.report_recovery_rebinding_controls import effect
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-rebinding-controls-v1-20261116'
PROOF = ROOT/'results/recovery-rebinding-controls-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-refresh-probe-preflight-v1.md'


def implementation():
    files = [Path(__file__).resolve(), ROOT/'repro/recovery_refresh_learning/__init__.py',
             ROOT/'repro/recovery_refresh_learning/compiler.py', ROOT/'repro/recovery_search/execution_audit.py']
    return {'fixed_baseline': previous.implementation(),
            'probe': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def events(directory):
    result, site, body, used = [], None, None, 0
    for message in read(directory/'native_runtime/messages.json'):
        if message.get('role') != 'tool': continue
        for line in json.loads(message['content']).get('stdout', '').splitlines():
            if line.startswith('REFRESH_RECOVERY_SITE '):
                if site is not None or body is not None: raise ValueError('unconsumed site log')
                site = json.loads(line.split(' ', 1)[1])
                if site['repair_invocations_before'] != used: raise ValueError('repair count differs')
            elif line.startswith('REFRESH_RECOVERY_BODY '):
                if site is None or body is not None: raise ValueError('orphan body log')
                body = json.loads(line.split(' ', 1)[1])
                if body['checkpoint'] != site['checkpoint']: raise ValueError('body site differs')
            elif line.startswith('MONITOR_EVENT '):
                native = json.loads(line.split(' ', 1)[1])
                if bool(site is not None) != native['check'] or bool(body is not None) != native['repaired']:
                    raise ValueError('native intervention/log mismatch')
                if site is not None:
                    if (site['checkpoint'] != native['index'] or site['step'] != native['step']
                            or site['decision'] != native['fired']): raise ValueError('native decision differs')
                    result.append({'site': site, 'body': body, 'native': native})
                used += int(native['repaired'])
                site, body = None, None
    if site is not None or body is not None: raise ValueError('unterminated intervention')
    return result


def choose(directory):
    available = [e['site'] for e in events(directory)
                 if e['site']['budget'] > 0 and e['site']['repair_invocations_before'] < 2]
    return min(available, key=lambda s: (s['features']['reached'], s['checkpoint'])) if available else None


def semantic_trace(directory):
    return [{k:v for k,v in e.items() if k != 'wall_s'} for e in read(directory/'public_trace.json')]


def parity(directory, original):
    a, b = (read(d/'result.json') for d in (directory, original))
    return bool(all(a[k] == b[k] for k in ('success', 'env_steps', 'public_state_queries',
                    'initial_scene_sha256', 'initial_observation_sha256'))
                and all(read(directory/p) == read(original/p) for p in ('actions.json', 'final_state.json'))
                and semantic_trace(directory) == semantic_trace(original))


def prepare(out):
    prior = previous.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if (not proof['complete_valid'] or proof['manifest_sha256'] != prior['sha256']
            or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/report_recovery_rebinding_controls.py')):
        raise ValueError('complete original controller audit required; its mechanism gate is not substituted')
    published(PROOF.parent, PROOF.name)
    cases = [c for c in prior['cases'] if c['seed'] == 1803]
    if len(cases) != 6: raise ValueError('six fixed exposed cases required')
    base = read(SOURCE/'base.json')
    parents = {i: read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {i: application(parent, base, ref) for i, parent in parents.items()}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'base.json', base)
    for i in parents:
        write_new(out/'parents'/f'{i}.json', parents[i])
        write_new(out/'prepared/references'/f'{i}.json', apps[i])
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json', SOURCE/'matrices/refresh_open_simple.json']
    write_new(out/'manifest.json', seal({'schema': 'recovery-refresh-probe-preflight-v1',
        'implementation': implementation(), 'inputs': inputs, 'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': cases, 'ref': ref, 'limits': {'rollout': 18, 'model_call': 0},
        'budget_owner': 'recovery_refresh_probe_preflight_v1', 'watchdog_s': 180, 'model_timeout_s': 75,
        'selection': 'One available site per case: unreached first, then earliest index; no final outcomes.',
        'scope': 'Interface parity and paired-state validation on exposed cases; fixed simple probe body, no generated or learned capability.'}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for root, entries in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, h in entries.items():
            if sha(root/rel) != h: raise ValueError('frozen input drift')
    return m


def probe_app(out, m, case, point, action):
    base = read(out/'base.json')
    return application(read(out/'parents'/f"{case['program']}.json"), base, m['ref'],
        checkpoint=point['checkpoint'], body=base['pair']['repair_body'] if action == 'force' else None)


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original_run = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']: raise ValueError('unexpected native child')
            return original_run([*command[:2], 'repro.recovery_rebinding.episode', *command[3:]], *args, **kwargs)
        hashes, rows = {}, {}
        with patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for case in m['cases']:
                app = read(out/'prepared/references'/f"{case['program']}.json")
                rows[case['id']] = engine.execute_one(out, m, case, 'references', app['program'], None, ledger)
            path = out/'matrices/references.json'
            write_new(path, rows)
            hashes['references'] = sha(path)
            comparisons = {cid: bool(row['valid'] and parity(out/'references'/cid, SOURCE/'refresh_open_simple'/cid)) for cid, row in rows.items()}
            write_new(out/'reference-parity.json', comparisons)
            passed = all(comparisons.values())
            if passed:
                plan = {c['id']: choose(out/'references'/c['id']) for c in m['cases']}
                write_new(out/'probe-plan.json', seal({'sites': plan, 'reference_matrix_sha256': hashes['references']}))
                for action in ('skip', 'force'):
                    for case in m['cases']:
                        if plan[case['id']] is not None:
                            write_new(out/'prepared'/action/(case['id']+'.json'), probe_app(out, m, case, plan[case['id']], action))
                for action in ('skip', 'force'):
                    rows = {}
                    for case in m['cases']:
                        if plan[case['id']] is None: continue
                        app = read(out/'prepared'/action/(case['id']+'.json'))
                        rows[case['id']] = engine.execute_one(out, m, case, action, app['program'], None, ledger)
                    path = out/'matrices'/f'{action}.json'
                    write_new(path, rows)
                    hashes[action] = sha(path)
        write_new(out/'results.json', {'status': 'finished' if passed else 'reference_parity_failed',
            'manifest_sha256': m['sha256'], 'matrices': hashes, 'reference_parity_sha256': sha(out/'reference-parity.json'),
            'probe_plan_sha256': sha(out/'probe-plan.json') if passed else None, 'budget': ledger.summary()})


def checkpoint_state(directory, site):
    for item in read(directory/'public_trace.json'):
        if item['name'] != 'view_env_state': continue
        returned = item['returned']
        state = returned['state']
        if state.get('step', returned.get('step')) == site['step'] and state.get('arm', 0) == site['arm']:
            return {'returned': returned, 'all_arm_host_states': item['before']}
    raise ValueError('selected public observation missing')


def audit(out, destination):
    m, terminal = verify(out), read(out/'results.json')
    if terminal['manifest_sha256'] != m['sha256']: raise ValueError('terminal binding differs')
    with patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if budget != terminal['budget'] or budget['unsettled']: raise ValueError('unsettled accounting')
    matrices, covered, injections = {}, set(), []
    for arm, h in terminal['matrices'].items():
        path = out/'matrices'/f'{arm}.json'
        if sha(path) != h: raise ValueError('matrix changed')
        matrices[arm] = read(path)
    comparisons = {c['id']: bool(matrices['references'][c['id']]['valid'] and parity(out/'references'/c['id'], SOURCE/'refresh_open_simple'/c['id'])) for c in m['cases']}
    if comparisons != read(out/'reference-parity.json') or sha(out/'reference-parity.json') != terminal['reference_parity_sha256']:
        raise ValueError('parity disposition differs')
    passed = all(comparisons.values())
    if terminal['status'] != ('finished' if passed else 'reference_parity_failed'): raise ValueError('terminal status differs')
    plan = {c['id']: choose(out/'references'/c['id']) for c in m['cases']} if passed else {}
    if passed:
        recorded = verify_seal(read(out/'probe-plan.json'))
        if recorded != seal({'sites': plan, 'reference_matrix_sha256': terminal['matrices']['references']}) or sha(out/'probe-plan.json') != terminal['probe_plan_sha256']:
            raise ValueError('site selection changed')
    if set(matrices) != ({'references', 'skip', 'force'} if passed else {'references'}): raise ValueError('arm coverage differs')
    for arm, rows in matrices.items():
        expected = {c['id'] for c in m['cases'] if arm == 'references' or plan[c['id']] is not None}
        if set(rows) != expected: raise ValueError('case coverage differs')
        for case in (c for c in m['cases'] if c['id'] in expected):
            cid, pid = case['id'], case['program']
            app = application(read(out/'parents'/f'{pid}.json'), read(out/'base.json'), m['ref']) if arm == 'references' else probe_app(out, m, case, plan[cid], arm)
            prepared = out/'prepared'/arm/(f'{pid}.json' if arm == 'references' else cid+'.json')
            if digest(json.loads(json.dumps(app))) != digest(read(prepared)): raise ValueError('source reconstruction differs')
            directory, row = out/arm/cid, rows[cid]
            job = read(directory.parent/(cid+'-job.json'))
            if (job['program'] != app['program'] or job['case']['seed'] != case['seed'] or job['policy'] is not None
                    or job['scenario_parameters'] != case['parameters'] or row['result'] != read(directory/'result.json')
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']):
                raise ValueError('planned native pair differs')
            covered.add(arm+'/'+cid)
            injections.append(effect(directory, row['result'], case))
            events(directory)
    if covered != {r['path'] for r in execution['episode_rows']} or len(covered) != budget['consumed']['rollout']:
        raise ValueError('unreported native execution')
    pairs = []
    for case in m['cases'] if passed else []:
        cid = case['id']
        if plan[cid] is None: continue
        index = plan[cid]['checkpoint']
        directories = [out/arm/cid for arm in ('skip', 'force')]
        traces = [events(d) for d in directories]
        selected = [[e for e in t if e['site']['checkpoint'] == index] for t in traces]
        if any(len(t) != 1 for t in selected): raise ValueError('selected intervention missing')
        left, right = (t[0] for t in selected)
        ignored = ('selected_for_probe', 'policy', 'decision')
        contexts = [{k:v for k,v in e['site'].items() if k not in ignored} for e in (left, right)]
        reference_context = {k:v for k,v in plan[cid].items() if k not in ignored}
        prefix = [read(d/'actions.json')[:left['site']['step']] for d in directories]
        observations = [checkpoint_state(d, e['site']) for d,e in zip(directories,(left,right))]
        before = [[e for e in t if e['site']['checkpoint'] < index] for t in traces]
        equal = contexts[0] == contexts[1] == reference_context and prefix[0] == prefix[1] and observations[0] == observations[1] and before[0] == before[1]
        forced = bool(not left['native']['fired'] and not left['native']['repaired'] and left['native']['repair_steps'] == 0
                      and right['native']['fired'] and right['native']['repaired'] and right['body']
                      and right['body']['body_sha256'] == body_digest(read(out/'base.json')['pair']['repair_body']))
        pairs.append({'case': cid, 'checkpoint': index, 'paired_context_and_prefix_equal': equal,
                      'skip_and_force_verified': forced, 'forced_body_steps': right['native']['repair_steps'],
                      'skip_success': matrices['skip'][cid]['result']['success'], 'force_success': matrices['force'][cid]['result']['success']})
    complete = execution['invalid_executions'] == 0
    report = seal({'schema': 'recovery-refresh-probe-preflight-audit-v1', 'audit_valid': True,
        'complete_valid': complete, 'reference_parity': comparisons, 'pairs': pairs,
        'preflight_passed': bool(complete and passed and pairs and all(p['paired_context_and_prefix_equal'] and p['skip_and_force_verified'] for p in pairs)
                                 and all(e['verified'] for e in injections)),
        'manifest_sha256': m['sha256'], 'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
        'costs': {'native_attempts': len(covered), 'physical_steps': sum(r['steps'] or 0 for r in execution['episode_rows']),
                  'public_queries': sum(r['queries'] or 0 for r in execution['episode_rows']), 'model_calls': 0},
        'prior_control_attempts': 72, 'scope': m['scope']})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('complete_valid', 'preflight_passed', 'costs', 'pairs')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--run', action='store_true')
    modes.add_argument('--audit', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('explicit repository run required')
    if args.audit:
        destination = args.audit.resolve()
        if not destination.is_relative_to(ROOT/'results'): raise ValueError('explicit repository report required')
        audit(out, destination)
    elif args.run: run(out)
    else: prepare(out)


if __name__ == '__main__': main()
