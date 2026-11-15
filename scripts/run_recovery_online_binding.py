"""Freeze, run and audit online source-binding comparators on exposed scenes."""
import argparse
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.paired.suite import suite_lock
from repro.recovery_online_binding.compiler import application, ARMS
from repro.recovery_disturbance.scenarios import specification
from repro.recovery_search import engine, execution_audit
from repro.recovery_joint_state.compact import logged
from repro.recovery_joint_state.study import summarize, contrast
from scripts import run_recovery_joint_state_v2 as prior
from scripts.report_recovery_rebinding_controls import effect
from scripts.run_recovery_memory_preflight import semantic_trace
from scripts.run_recovery_refresh_probe_preflight import parity
from scripts.run_recovery_fixed_pool import published

SOURCE = ROOT/'runs/recovery-joint-state-diagnostic-v2-20261116'
PROOF = ROOT/'results/recovery-joint-state-diagnostic-v2-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-online-binding-v1.md'


def implementation():
    files = [Path(__file__), ROOT/'repro/recovery_online_binding/__init__.py',
             ROOT/'repro/recovery_online_binding/compiler.py']
    return {'previous': prior.implementation(),
            'online': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def prepare(out):
    with prior.revision():
        previous = prior.original.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if not (proof['complete_valid'] and proof['mechanism_comparison_valid']
            and proof['manifest_sha256'] == previous['sha256']
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')
            and proof['auditor_sha256'] == sha(ROOT/'scripts/run_recovery_joint_state_v2.py')):
        raise ValueError('complete prior diagnostic required')
    published(PROOF.parent, PROOF.name)
    parents = {i: read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    base = read(SOURCE/'base.json')
    ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    apps = {arm: {i: application(p, base, ref, arm) for i,p in parents.items()} for arm in ARMS}
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'base.json', base)
    for i,p in parents.items():
        write_new(out/'parents'/f'{i}.json', p)
    for arm, group in apps.items():
        for i, app in group.items():
            write_new(out/'prepared'/arm/f'{i}.json', app)
    inputs = {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()}
    external = [PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json', SOURCE/'matrices/plain.json']
    write_new(out/'manifest.json', seal({'schema': 'online-binding-validation-v1',
        'implementation': implementation(), 'inputs': inputs,
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'cases': previous['cases'], 'arms': list(ARMS), 'ref': ref,
        'limits': {'rollout': 48, 'model_call': 0}, 'budget_owner': 'online_binding_validation_v1',
        'watchdog_s': 180, 'model_timeout_s': 75,
        'scope': 'All exposed cases; fixed online controls, no learned semantic repair or transfer claim.'}))


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation() or m['arms'] != list(ARMS):
        raise ValueError('implementation drift')
    for root, files in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p) != h:
                raise ValueError('frozen input changed')
    if len(m['cases']) != 12 or m['limits'] != {'rollout': 48, 'model_call': 0}:
        raise ValueError('cohort or budget drift')
    if reconstruct:
        for arm in ARMS:
            for i in range(3):
                app = application(read(out/'parents'/f'{i}.json'), read(out/'base.json'), m['ref'], arm)
                if digest(app) != digest(read(out/'prepared'/arm/f'{i}.json')):
                    raise ValueError('compiled source differs')
    return m


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    with suite_lock(out):
        ledger = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner'], create=True)
        original = engine.run_process
        def process(command, *args, **kwargs):
            if command[1:3] != ['-m', 'repro.adaptive_monitor.episode']:
                raise ValueError('unexpected native worker')
            return original([*command[:2], 'repro.recovery_rebinding.episode', *command[3:]], *args, **kwargs)
        hashes = {}
        with patch.object(engine, 'specification', specification), patch.object(engine, 'run_process', process):
            for arm in ARMS:
                rows = {}
                for case in m['cases']:
                    app = read(out/'prepared'/arm/f"{case['program']}.json")
                    rows[case['id']] = engine.execute_one(out, m, case, arm, app['program'], None, ledger)
                write_new(out/'matrices'/f'{arm}.json', rows)
                hashes[arm] = sha(out/'matrices'/f'{arm}.json')
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'matrices': hashes, 'budget': ledger.summary()})


def decisions(directory, app, horizon):
    events = logged(directory, 'ONLINE_BINDING_SITE')
    snapshots = logged(directory, 'MEMORY_PATCH_EVENT')
    blocks = app['online_binding']['blocks']
    if len(events) != len(snapshots) or not events:
        raise ValueError('online decision/snapshot coverage differs')
    ids = [e['statement'] for e in events]
    declared = [b['statement'] for b in blocks]
    # Source is straight-line; no silently missing interior decision is allowed.
    if ids != declared[:len(ids)] or len(ids) > len(declared):
        raise ValueError('online source order differs')
    scale = read(directory/'public_trace.json')[0]['returned']['state']['world_scale']
    if type(scale) not in (int,float) or not math.isfinite(scale) or scale <= 0:
        raise ValueError('invalid public world scale')
    mode, used, replay = app['online_binding']['mode'], 0, []
    for e, snap, block in zip(events, snapshots, blocks):
        roots, direct = block['available_roots'], block['direct_roots']
        if e['statement'] != snap['statement'] or e['used_before'] != used:
            raise ValueError('decision state differs')
        if any(set(snap[k]) != set(roots) for k in ('before','fresh','after')):
            raise ValueError('binding snapshot roots differ')
        distances = []
        for name in direct:
            a,b = snap['before'][name],snap['fresh'][name]
            if not (isinstance(a,list) and isinstance(b,list) and len(a)==len(b)==3
                    and all(type(x) in (int,float) and math.isfinite(x) for x in a+b)):
                raise ValueError('nonfinite position evidence')
            distances.append(math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))/scale)
        distance = max(distances, default=0.)
        trigger = bool(block['single'] and direct and len(direct)<len(roots)
                       and distance>=.001 and e['step']<horizon and used==0)
        if mode == 'open_jaw':
            trigger = bool(block['open_command'] and e['step']<horizon)
        selected = (direct if mode=='partial' else roots if mode in ('full','open_jaw') else []) if trigger else []
        if (e['trigger'] is not trigger or not math.isclose(e['distance_m'],distance,rel_tol=1e-12,abs_tol=1e-15)
                or snap['selected_roots'] != selected):
            raise ValueError('online decision does not replay')
        for name in roots:
            if snap['after'][name] != snap['fresh' if name in selected else 'before'][name]:
                raise ValueError('binding write differs')
        replay.append({'statement':e['statement'], 'step':e['step'], 'trigger':trigger,
                       'selected':selected, 'before':snap['before'], 'fresh':snap['fresh']})
        used += int(trigger)
    return replay


def audit(out, destination):
    m, terminal = verify(out, True), read(out/'results.json')
    if terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']:
        raise ValueError('terminal differs')
    with patch.object(execution_audit, 'specification', specification):
        execution = execution_audit.audit(out, implementation())
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    if budget != terminal['budget'] or budget['unsettled'] or budget['consumed'] != m['limits']:
        raise ValueError('complete 48-attempt accounting required')
    matrices, histories, records, covered = {}, {}, [], set()
    old = read(SOURCE/'matrices/plain.json')
    for arm in ARMS:
        path = out/'matrices'/f'{arm}.json'
        if sha(path) != terminal['matrices'][arm]:
            raise ValueError('matrix changed')
        rows = read(path)
        if set(rows) != {c['id'] for c in m['cases']}:
            raise ValueError('case coverage differs')
        matrices[arm] = rows
        for c in m['cases']:
            cid = c['id'];directory = out/arm/cid
            app = read(out/'prepared'/arm/f"{c['program']}.json")
            row, job = rows[cid], read(directory.parent/(cid+'-job.json'))
            result = read(directory/'result.json')
            expected_case = {'id':arm+'/'+cid,'seed':c['seed'],
                'condition':specification(c['parameters'],app['program']['task'],app['program']['max_episode_steps'])['condition']}
            if (job['program'] != app['program'] or job['case'] != expected_case or job['policy'] is not None
                    or job['scenario_parameters'] != c['parameters'] or row['result'] != result
                    or row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']):
                raise ValueError('planned execution differs')
            reference = SOURCE/'plain'/cid
            if old[cid]['result'] != read(reference/'result.json'):
                raise ValueError('reference result changed')
            for p,h in old[cid]['result']['evidence_sha256'].items():
                if sha(reference/p) != h:
                    raise ValueError('reference raw evidence changed')
            initial = all(result[k] == old[cid]['result'][k] for k in ('initial_scene_sha256','initial_observation_sha256'))
            baseline_parity = parity(directory, reference) if arm == 'none' else None
            replay = decisions(directory, app, app['program']['max_episode_steps'])
            histories[arm,cid] = replay
            injection = effect(directory, result, c)
            records.append({'arm':arm,'case':cid,'condition':c['condition_group'],'valid':row['valid'],
                'success':bool(row['valid'] and result['success']), 'same_initial':initial,
                'baseline_parity':baseline_parity, 'logged_sites':len(replay),
                'triggered_sites':sum(e['trigger'] for e in replay),
                'committed_sites':sum(bool(e['selected']) for e in replay),
                'steps':result['env_steps'],'queries':result['public_state_queries'],'injection':injection})
            covered.add(arm+'/'+cid)
    if covered != {r['path'] for r in execution['episode_rows']}:
        raise ValueError('unaccounted native attempt')
    pairs = []
    for c in m['cases']:
        cid = c['id']; ref = histories['none',cid]
        first = next((i for i,e in enumerate(ref) if e['trigger']), None)
        for arm in ('partial','full'):
            other = histories[arm,cid]
            if first is None:
                matched = parity(out/'none'/cid,out/arm/cid)
            else:
                fields = ('statement','step','trigger','before','fresh')
                left = [{k:e[k] for k in fields} for e in ref[:first+1]]
                right = [{k:e[k] for k in fields} for e in other[:first+1]]
                step = ref[first]['step']
                matched = left==right and read(out/'none'/cid/'actions.json')[:step]==read(out/arm/cid/'actions.json')[:step]
            pairs.append({'arm':arm,'case':cid,'first_trigger':first,'predecision_match':bool(matched)})
    complete = execution['invalid_executions']==0
    passed = complete and all(r['same_initial'] and r['baseline_parity'] is not False for r in records) and all(p['predecision_match'] for p in pairs)
    report = seal({'schema':'online-binding-validation-audit-v1','audit_valid':True,'complete_valid':complete,
        'online_validation_passed':bool(passed),'manifest_sha256':m['sha256'],
        'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'records':records,'predecision_pairs':pairs,
        'summaries':{arm:summarize(rows) for arm,rows in matrices.items()},
        'contrasts':{arm+'_to_partial':contrast(matrices[arm],matrices['partial']) for arm in ('none','full','open_jaw')},
        'costs':{'native_attempts':len(covered),'physical_steps':sum(r['steps'] or 0 for r in execution['episode_rows']),
                 'public_queries':sum(r['queries'] or 0 for r in execution['episode_rows']),'model_calls':0,
                 'invalid_executions':execution['invalid_executions']},
        'scope':m['scope'],'learned_method_admitted':False,'transfer_executed':False})
    write_new(destination, report)
    print(json.dumps({k:report[k] for k in ('complete_valid','online_validation_passed','summaries','costs')}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--run',action='store_true')
    group.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('repository run required')
    if args.audit:
        dest=args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'):
            raise ValueError('repository result required')
        audit(out,dest)
    elif args.run:
        run(out)
    else:
        prepare(out)


if __name__=='__main__':
    main()
