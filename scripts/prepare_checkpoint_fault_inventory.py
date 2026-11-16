"""Inventory every source-move checkpoint using paired audited clean traces."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.recovery_checkpoint_fault.planning import checkpoints, unique_schedules
from repro.recovery_runtime_suffix.context import contexts
from repro.recovery_joint_state.compact import logged
from scripts import run_motion_progress_control as progress

PROTOCOL = ROOT/'docs/recovery-checkpoint-fault-inventory-v1.md'
PROGRESS = ROOT/'runs/recovery-motion-progress-control-v1-20261116'
PROGRESS_PROOF = ROOT/'results/recovery-motion-progress-control-v1-20261116/final-audit.json'
BASE = progress.SOURCE
BASE_PROOF = progress.PROOF
PARENTS = ROOT/'runs/recovery-fresh-source-replay-v1-20261116/parents'


def prepare():
    manifests = {'regrasp':progress.distribution.verify(BASE), 'fixed_progress':progress.verify(PROGRESS)}
    if manifests['regrasp']['cases'] != manifests['fixed_progress']['cases']:
        raise ValueError('exactly paired source/scene cases required')
    dependencies = {}
    proofs = {}
    roots = {'regrasp':BASE, 'fixed_progress':PROGRESS}
    for name, root, path, auditor in (
            ('regrasp', BASE, BASE_PROOF, progress.distribution),
            ('fixed_progress', PROGRESS, PROGRESS_PROOF, progress)):
        proof = verify_seal(read(path)); manifest = manifests[name]
        if (not proof['complete_accounting'] or not proof['comparison_valid']
                or proof['manifest_sha256'] != manifest['sha256']
                or proof['terminal_sha256'] != sha(root/'results.json')
                or proof['auditor_sha256'] != sha(auditor.__file__)):
            raise ValueError('complete native comparator proof required')
        proofs[name] = proof
        for source in (path, root/'manifest.json', root/'results.json'):
            dependencies[source.relative_to(ROOT).as_posix()] = sha(source)

    def bound(name, path):
        path = path.resolve(); rel = path.relative_to(roots[name]).as_posix()
        actual = sha(path)
        if proofs[name]['raw_inputs'].get(rel) != actual:
            raise ValueError('used clean evidence is not bound by its native audit')
        dependencies[path.relative_to(ROOT).as_posix()] = actual
        return read(path)

    clean = [c for c in manifests['regrasp']['cases'] if c['condition_label'] == 'clean']
    if len(clean) != 12 or len({c['program'] for c in clean}) != 6:
        raise ValueError('all six sources and both clean scenes required')
    rows = []
    for case in clean:
        parent_path = PARENTS/f"{case['program']}.json"
        parent = read(parent_path); sites = contexts(parent)
        dependencies[parent_path.relative_to(ROOT).as_posix()] = sha(parent_path)
        for name, root in roots.items():
            records = [r for r in proofs[name]['records'] if r['case'] == case['id']
                and (name != 'regrasp' or r['arm'] == 'regrasp')]
            if len(records) != 1 or not records[0]['valid']:
                raise ValueError('qualified clean case missing')
            app_path = root/'prepared'/f"{case['program']}.json" if name == 'fixed_progress' else root/'prepared/regrasp'/f"{case['program']}.json"
            app = bound(name, app_path)
            if (app['direct_attachment']['parent_sha256'] != parent['sha256']
                    or not app['direct_attachment']['only_native_api_wrapping']):
                raise ValueError('clean checkpoint does not belong to unchanged source')
            directory = root/name/case['id']
            result = bound(name, directory/'result.json')
            actions = bound(name, directory/'actions.json')
            trace = bound(name, directory/'public_trace.json')
            bound(name, directory/'native_runtime/messages.json')
            if result['env_steps'] != len(actions): raise ValueError('clean physical clock differs')
            planned = checkpoints(logged(directory, 'MONITOR_EVENT'), actions, trace, sites,
                horizon=result['max_episode_steps'], duration=3)
            for row in planned:
                row.update(id=f"{name}/{case['id']}/checkpoint-{row['checkpoint']}", controller=name,
                    program=case['program'], source=case['source'], task=case['task'], seed=case['seed'],
                    clean_case=case['id'], fault_arm=case['parameters']['arm'],
                    clean_directory=directory.relative_to(ROOT).as_posix(), program_sha256=result['program_sha256'])
                if row['supported']:
                    row['clean_action_prefix_sha256'] = digest(actions[:row['start_step']])
                    row['parameters'] = {'enabled':True, 'arm':row['fault_arm'], 'start':row['start_step'], 'duration':3}
                rows.append(row)
    rows = unique_schedules(rows)
    grouped = {}
    for row in rows:
        grouped.setdefault((row['program'], row['seed'], row['checkpoint']), {})[row['controller']] = row
    pairs = []
    for (pid, seed, index), group in grouped.items():
        if set(group) != set(roots): raise ValueError('missing controller checkpoint position')
        left, right = group['regrasp'], group['fixed_progress']
        if left['source_statement'] != right['source_statement']: raise ValueError('source phase mismatch')
        supported = left['supported'] and right['supported']
        pairs.append({'program':pid, 'seed':seed, 'checkpoint':index, 'source_statement':left['source_statement'],
            'both_supported':supported, 'positions':{name:r['id'] for name,r in group.items()},
            'start_steps':{name:r.get('start_step') for name,r in group.items()},
            'same_clock':left['start_step']==right['start_step'] if supported else None,
            'same_first_requested_action':left['first_action']==right['first_action'] if supported else None,
            'same_state_before_first_action':left['state_before_first_action']==right['state_before_first_action'] if supported else None})
    files = [Path(__file__), ROOT/'repro/recovery_checkpoint_fault/planning.py',
        ROOT/'repro/recovery_runtime_suffix/context.py', ROOT/'repro/recovery_joint_state/compact.py',
        ROOT/'repro/recovery_joint_state/study.py', PROTOCOL]
    summary = {'clean_program_scene_pairs':len(clean), 'checkpoint_pairs':len(pairs), 'controller_positions':len(rows),
        'supported_positions':sum(r['supported'] for r in rows),
        'unsupported_reasons':dict(Counter(r['reason'] for r in rows if not r['supported'])),
        'coincident_schedule_aliases':sum(r.get('schedule_alias',False) for r in rows),
        'unique_supported_schedules':sum(r['supported'] and not r['schedule_alias'] for r in rows),
        'paired_supported_checkpoints':sum(p['both_supported'] for p in pairs),
        'paired_checkpoints_at_different_clocks':sum(p['both_supported'] and not p['same_clock'] for p in pairs)}
    return seal({'schema':'clean-source-checkpoint-fault-inventory-v1',
        'implementation':{p.relative_to(ROOT).as_posix():sha(p) for p in files}, 'inputs':dependencies,
        'records':rows, 'pairs':pairs, 'summary':summary,
        'new_native_attempts':0, 'new_model_calls':0,
        'scope':'Every source-move checkpoint on both audited clean comparator trajectories. Prospective perturbation inventory only, no fault execution or efficacy claim. Same source phase does not imply identical state, budget or next action. Exposed development sources/scenes; no held-out transfer.'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = prepare(); write_new(args.out.resolve(), result)
    print(result['summary'])
