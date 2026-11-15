"""Audit-bound behavior and paired costs for the fresh-source fixed-rule screen."""
import argparse
import ast
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.analysis import python_cells
from repro.recovery_joint_state.compact import logged
from scripts import run_fresh_source_screen as study
from scripts.run_recovery_refresh_probe_preflight import parity, semantic_trace


def first_difference(left, right):
    for index, (a, b) in enumerate(zip(left, right)):
        if a != b: return index
    return min(len(left), len(right)) if len(left) != len(right) else None


def divergence(left, right):
    """Report the first numerical write difference, retaining unequal prefixes."""
    for index, (a, b) in enumerate(zip(left['events'], right['events'])):
        if a['statement'] != b['statement']: raise ValueError('unaligned source statements')
        if a['snapshot']['after'] == b['snapshot']['after']: continue
        before_equal = all(a['snapshot'][k] == b['snapshot'][k] for k in ('before', 'fresh'))
        same_step = a['step'] == b['step']
        return {'event_index': index, 'statement': a['statement'], 'steps': [a['step'], b['step']],
                'same_before_and_fresh': before_equal,
                'same_physical_prefix': same_step and left['actions'][:a['step']] == right['actions'][:b['step']],
                'left_selected': a['snapshot']['selected_roots'], 'right_selected': b['snapshot']['selected_roots'],
                'changed_roots': sorted(k for k in a['snapshot']['after']
                                        if a['snapshot']['after'][k] != b['snapshot']['after'][k]),
                'left_after_sha256': digest(a['snapshot']['after']), 'right_after_sha256': digest(b['snapshot']['after'])}
    return None


def analyze(root, proof):
    m = study.verify(root); audit = verify_seal(read(proof))
    if not (audit['complete_accounting'] and audit['complete_valid'] and audit['comparison_valid']
            and audit['manifest_sha256'] == m['sha256'] and audit['terminal_sha256'] == sha(root/'results.json')
            and audit['auditor_sha256'] == sha(study.__file__)):
        raise ValueError('complete valid transfer screen audit required')
    for path, expected in audit['raw_inputs'].items():
        if sha(root/path) != expected: raise ValueError('audited raw evidence changed')
    records = {(r['arm'], r['case']): r for r in audit['records']}
    episodes, statements, changes = {}, {}, []
    for c in m['cases']:
        pid = c['program']; parent = read(root/'prepared/original'/f'{pid}.json')['program']
        statements[pid] = [ast.unparse(n) for cell in python_cells(parent['responses']) for n in ast.parse(cell['code']).body]
        for arm in m['arms']:
            app = read(root/'prepared'/arm/f'{pid}.json')
            if 'program' not in app: continue
            directory = root/arm/c['id']; result = read(directory/'result.json')
            events = []
            if arm != 'original':
                snapshots = logged(directory, 'MEMORY_PATCH_EVENT'); decisions = records[arm, c['id']]['decisions']
                if len(snapshots) != len(decisions): raise ValueError('decision/snapshot count differs')
                for snap, decision in zip(snapshots, decisions):
                    if snap['statement'] != decision['statement']: raise ValueError('source event order differs')
                    events.append({'statement': snap['statement'], 'step': decision['step'], 'snapshot': snap})
                committed = sum(bool(e['snapshot']['selected_roots']) for e in events)
                actual = sum(e['snapshot']['before'] != e['snapshot']['after'] for e in events)
                changes.append({'arm': arm, 'case': c['id'], 'committed_sites': committed,
                                'changed_sites': actual, 'no_change_commits': committed-actual})
            episodes[arm, c['id']] = {'result': result, 'events': events, 'directory': directory,
                                      'actions': read(directory/'actions.json'), 'trace': semantic_trace(directory)}
    comparisons, aggregates = [], {}
    for left_arm, right_arm in itertools.combinations(m['arms'], 2):
        pairs = []
        for c in m['cases']:
            cid = c['id']
            if (left_arm, cid) not in episodes or (right_arm, cid) not in episodes: continue
            a = episodes[left_arm, cid]; b = episodes[right_arm, cid]
            write = divergence(a, b) if left_arm != 'original' else None
            if write is not None: write['source_motion'] = statements[c['program']][write['statement']]
            r = {'left': left_arm, 'right': right_arm, 'case': cid,
                 'left_success': a['result']['success'], 'right_success': b['result']['success'],
                 'left_steps': a['result']['env_steps'], 'right_steps': b['result']['env_steps'],
                 'left_queries': a['result']['public_state_queries'], 'right_queries': b['result']['public_state_queries'],
                 'identical_trajectory': parity(a['directory'], b['directory']),
                 'same_physical_actions': a['actions'] == b['actions'],
                 'first_action_difference': first_difference(a['actions'], b['actions']),
                 'first_public_trace_difference': first_difference(a['trace'], b['trace']),
                 'first_numeric_write_difference': write}
            pairs.append(r); comparisons.append(r)
        shared_success = [r for r in pairs if r['left_success'] and r['right_success']]
        aggregates[left_arm+'/'+right_arm] = {'paired_cases': len(pairs),
            'identical_trajectories': sum(r['identical_trajectory'] for r in pairs),
            'identical_physical_action_sequences': sum(r['same_physical_actions'] for r in pairs),
            'gains': [r['case'] for r in pairs if r['right_success'] and not r['left_success']],
            'regressions': [r['case'] for r in pairs if r['left_success'] and not r['right_success']],
            'paired_success_cases': [r['case'] for r in shared_success],
            'paired_success_left_steps': sum(r['left_steps'] for r in shared_success),
            'paired_success_right_steps': sum(r['right_steps'] for r in shared_success),
            'paired_success_left_queries': sum(r['left_queries'] for r in shared_success),
            'paired_success_right_queries': sum(r['right_queries'] for r in shared_success)}
    groups = []
    for c in m['cases']:
        classes = []
        for arm in m['arms']:
            if (arm, c['id']) not in episodes: continue
            found = next((g for g in classes if parity(episodes[g[0], c['id']]['directory'], episodes[arm, c['id']]['directory'])), None)
            if found is None: classes.append([arm])
            else: found.append(arm)
        groups.append({'case': c['id'], 'identical_trajectory_groups': classes,
                       'unsupported_arms': [arm for arm in m['arms'] if (arm, c['id']) not in episodes]})
    return seal({'schema': 'fresh-source-fixed-behavior-analysis-v1', 'implementation_sha256': sha(__file__),
        'dependencies': {'scripts/run_recovery_refresh_probe_preflight.py': sha(ROOT/'scripts/run_recovery_refresh_probe_preflight.py'),
                         'repro/recovery_joint_state/compact.py': sha(ROOT/'repro/recovery_joint_state/compact.py')},
        'primary_audit': proof.relative_to(ROOT).as_posix(), 'primary_audit_sha256': sha(proof),
        'manifest_sha256': m['sha256'], 'comparisons': comparisons, 'aggregates': aggregates,
        'behavior_groups': groups, 'binding_changes': changes,
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Descriptive fixed-rule new-source development contrasts, not isolated variable interventions. Shared-success cost comparisons retain their exact selected case lists; they do not replace full-denominator success.'})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True); p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); args = p.parse_args()
    report = analyze(args.root.resolve(), args.audit.resolve()); write_new(args.out, report)
    print(json.dumps({'pairs': len(report['comparisons']), 'aggregates': report['aggregates']}), flush=True)


if __name__ == '__main__': main()
