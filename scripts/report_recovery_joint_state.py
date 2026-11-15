"""Reconstruct factorial applications, shared prefixes, actual commits and costs."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import execution_audit
from repro.recovery_joint_state import study
from repro.recovery_joint.compiler import body_digest
from scripts import run_recovery_joint_state as runner
from scripts.run_recovery_refresh_probe_preflight import parity, events, checkpoint_state
from scripts.report_recovery_rebinding_controls import effect


def audit(out):
    m, terminal = runner.verify(out), read(out/'results.json')
    if terminal['manifest_sha256'] != m['sha256']: raise ValueError('terminal binding differs')
    with patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, runner.implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if budget != terminal['budget'] or budget['unsettled'] or budget['consumed']['model_call']:
        raise ValueError('settled zero-model accounting required')
    matrices = {}
    for arm,h in terminal['matrices'].items():
        p = out/'matrices'/f'{arm}.json'
        if sha(p) != h: raise ValueError('matrix changed')
        matrices[arm] = read(p)
    parents = {i: read(out/'parents'/f'{i}.json') for i in range(3)}
    base = read(out/'base.json')
    checks = {c['id']: bool(matrices['plain'][c['id']]['valid'] and matrices['references'][c['id']]['valid']
              and parity(out/'plain'/c['id'], out/'references'/c['id'])) for c in m['cases']}
    if checks != read(out/'reference-parity.json') or sha(out/'reference-parity.json') != terminal['reference_parity_sha256']:
        raise ValueError('reference parity disposition differs')
    passed = all(checks.values())
    if terminal['status'] != ('finished' if passed else 'reference_parity_failed'):
        raise ValueError('reference gate bypassed')
    selections = {c['id']: study.choose(out/'references'/c['id'], parents[c['program']], m['threshold_m']) for c in m['cases']} if passed else {}
    if passed:
        if (verify_seal(read(out/'probe-plan.json')) != seal({'selections': selections, 'reference_matrix_sha256': terminal['matrices']['references']})
                or sha(out/'probe-plan.json') != terminal['probe_plan_sha256']):
            raise ValueError('selection changed after outcomes')
    if set(matrices) != ({'plain', 'references', *study.ARMS} if passed else {'plain', 'references'}):
        raise ValueError('arm coverage differs')
    selected_ids = {k for k,v in selections.items() if v['selected'] is not None}
    covered, injections, commits, initial = set(), [], [], []
    cache = {}
    for arm,rows in matrices.items():
        ids = {c['id'] for c in m['cases']} if arm in ('plain','references') else selected_ids
        if set(rows) != ids: raise ValueError('case coverage differs')
        for c in (c for c in m['cases'] if c['id'] in ids):
            cid, pid = c['id'], c['program']
            selected = selections.get(cid, {}).get('selected')
            key = (pid, arm, selected['site']['statement'] if arm in study.ARMS else None)
            if key not in cache:
                cache[key] = (study.reference_app(parents[pid], base, m['ref'], arm) if arm in ('plain','references')
                              else study.probe_app(parents[pid], base, m['ref'], selected, arm))
            app = cache[key]
            filename = f'{pid}.json' if arm in ('plain','references') else cid+'.json'
            if digest(json.loads(json.dumps(app))) != digest(read(out/'prepared'/arm/filename)):
                raise ValueError('prepared source differs from reconstruction')
            directory, row = out/arm/cid, rows[cid]
            job = read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json') if (directory/'result.json').exists() else None
            receipt = read(directory/'receipt.json')
            if (job['program'] != app['program'] or job['case']['seed'] != c['seed'] or job['policy'] is not None
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != receipt or row['valid'] != receipt['valid']):
                raise ValueError('native job differs from plan')
            covered.add(arm+'/'+cid)
            if not row['valid']:
                injections.append({'arm': arm, 'case': cid, 'verified': False, 'reason': 'invalid_native_execution'})
                continue
            old = matrices['plain'][cid]['result']
            initial.append({'arm': arm, 'case': cid, 'equal': bool(old and all(result[k] == old[k]
                for k in ('initial_scene_sha256','initial_observation_sha256')))})
            injections.append({'arm': arm, 'case': cid, **effect(directory, result, c)})
            declared = {b['statement']: b for b in app['memory_interventions']['blocks']}
            patches = study.logged(directory, 'MEMORY_PATCH_EVENT')
            indices = [e['statement'] for e in patches]
            if indices != sorted(set(indices)) or not set(indices) <= set(declared): raise ValueError('patch sequence differs')
            for event in patches:
                block = declared[event['statement']]
                if (event['selected_roots'] != block['selected_roots']
                        or any(set(event[k]) != set(block['available_roots']) for k in ('before','fresh','after'))
                        or any(event['after'][name] != event['fresh' if name in block['selected_roots'] else 'before'][name] for name in block['available_roots'])):
                    raise ValueError('actual binding commit differs')
            commits.append({'arm': arm, 'case': cid, 'logged': len(patches), 'declared': len(declared),
                            'selected_commit_logged': arm not in study.ARMS or selected['site']['statement'] in indices})
            if arm != 'plain': events(directory)
    if (covered != {r['path'] for r in execution['episode_rows']}
            or len(covered) != budget['consumed']['rollout']
            or len(covered) != 24 + 6*len(selected_ids)):
        raise ValueError('attempt coverage/accounting differs')

    precommit_pairs, physical_pairs = [], []
    for cid in sorted(selected_ids):
        selection = selections[cid]['selected']
        reference = study.precommit(out/'references'/cid, selection)
        for arm in study.ARMS:
            row = matrices[arm][cid]
            reason, equal = None, False
            if row['valid']:
                try:
                    equal = study.precommit(out/arm/cid, selection) == reference
                except ValueError as error:
                    reason = str(error)
            else: reason = 'invalid_native_execution'
            precommit_pairs.append({'case': cid, 'arm': arm, 'paired': equal, 'reason': reason})
        index = selection['site']['checkpoint']
        for mask in ('none','partial','full'):
            left_arm, right_arm = mask+'_skip', mask+'_force'
            a,b = matrices[left_arm][cid], matrices[right_arm][cid]
            record = {'case': cid, 'mask': mask, 'paired': False, 'disposition': 'invalid_native_execution',
                      'body_steps': None, 'skip_success': (a['result'] or {}).get('success'),
                      'force_success': (b['result'] or {}).get('success')}
            if a['valid'] and b['valid']:
                directories = [out/arm/cid for arm in (left_arm,right_arm)]
                native = [[e for e in study.logged(d,'MONITOR_EVENT') if e['index'] == index] for d in directories]
                if all(len(e) == 1 for e in native):
                    na,nb = (e[0] for e in native)
                    keys = ('index','step','features','score','check','allowed','cache_miss')
                    equal = all(na[k] == nb[k] for k in keys)
                    equal &= read(directories[0]/'actions.json')[:na['step']] == read(directories[1]/'actions.json')[:nb['step']]
                    detail = [[e for e in events(d) if e['site']['checkpoint'] == index] for d in directories]
                    if not na['check'] and not nb['check']:
                        correct = not any(e[k] for e in (na,nb) for k in ('fired','repaired','repair_steps')) and detail == [[],[]]
                        record.update(paired=bool(equal and correct), disposition='endpoint_unavailable_after_original_move', body_steps=0)
                    elif all(len(e) == 1 for e in detail):
                        da,db = (e[0] for e in detail)
                        context = [{k:v for k,v in e['site'].items() if k != 'decision'} for e in (da,db)]
                        equal &= context[0] == context[1] and checkpoint_state(directories[0],da['site']) == checkpoint_state(directories[1],db['site'])
                        forced = (not na['fired'] and not na['repaired'] and na['repair_steps'] == 0
                                  and nb['fired'] and nb['repaired'] and db['body'] is not None
                                  and db['body']['body_sha256'] == body_digest(base['pair']['repair_body']))
                        record.update(paired=bool(equal and forced), disposition='forced_exact_fixed_body', body_steps=nb['repair_steps'])
                    else: record['disposition'] = 'endpoint_log_mismatch'
                else: record['disposition'] = 'original_move_monitor_missing'
            physical_pairs.append(record)
    complete = execution['invalid_executions'] == 0
    mechanism = bool(complete and passed and selected_ids and all(x['equal'] for x in initial)
                     and all(x['verified'] for x in injections) and all(x['paired'] for x in precommit_pairs+physical_pairs)
                     and all(x['selected_commit_logged'] for x in commits))
    contrasts = {}
    if passed:
        for left,right in (('none_skip','partial_skip'), ('none_skip','none_force'),
                           ('none_skip','partial_force'), ('partial_skip','partial_force'),
                           ('none_force','partial_force'), ('full_force','partial_force'),
                           ('full_skip','partial_skip')):
            contrasts[left+'_to_'+right] = study.contrast(matrices[left],matrices[right])
    return seal({'schema':'joint-state-diagnostic-audit-v1', 'audit_valid':True,
        'complete_valid':complete, 'mechanism_comparison_valid':mechanism,
        'manifest_sha256':m['sha256'], 'terminal_sha256':sha(out/'results.json'), 'auditor_sha256':sha(__file__),
        'reference_parity':checks, 'scheduled_cases':len(m['cases']), 'available_probe_cases':len(selected_ids),
        'unavailable_cases':[k for k,v in selections.items() if v['selected'] is None],
        'selection':selections, 'initial_states':initial, 'injections':injections,
        'commits':commits, 'precommit_pairs':precommit_pairs, 'physical_pairs':physical_pairs,
        'summaries':{arm:study.summarize(rows) for arm,rows in matrices.items()}, 'contrasts':contrasts,
        'costs':{'native_attempts':len(covered), 'physical_steps':sum(r['steps'] or 0 for r in execution['episode_rows']),
                 'public_queries':sum(r['queries'] or 0 for r in execution['episode_rows']), 'model_calls':0,
                 'invalid_executions':execution['invalid_executions']},
        'prior_costs':'12 binding validations, 18 physical-probe validations, earlier controls and discovery are additional.',
        'scope':m['scope'], 'learned_method_admitted':False, 'transfer_executed':False})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    root,dest=args.root.resolve(),args.out.resolve()
    if not root.is_relative_to(ROOT/'runs') or not dest.is_relative_to(ROOT/'results'): raise ValueError('repository paths required')
    report=audit(root)
    write_new(dest,report)
    print(json.dumps({k:report[k] for k in ('complete_valid','mechanism_comparison_valid','scheduled_cases','available_probe_cases','summaries','costs')}))


if __name__=='__main__':main()
