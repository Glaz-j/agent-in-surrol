"""Failure-inclusive acquisition yield and independently confirmed counterexamples."""
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha

KINDS = ('missed_failure', 'harmful_intervention', 'uncorrected_alarm', 'unnecessary_repair_for_completion')


def summarize(history, episodes):
    valid = [h for h in history if h['valid']]
    return {'pairs': len(history), 'interpretable_pairs': len(valid), 'unknown_evidence_pairs': len(history)-len(valid),
            'counterexample_pairs': sum(h['score'] > 0 for h in valid),
            **{k: sum(bool(h[k]) for h in valid) for k in KINDS},
            'physical_attempts': len(episodes), 'invalid_executions': sum(not e['valid'] for e in episodes),
            'steps': sum(e['steps'] or 0 for e in episodes), 'queries': sum(e['queries'] or 0 for e in episodes),
            'unknown_step_costs': sum(e['steps'] is None for e in episodes),
            'unknown_query_costs': sum(e['queries'] is None for e in episodes)}


def analyze(root, audit_path):
    a = read(audit_path)
    if not (a['audit_valid'] and a['complete_valid'] and a['results_sha256'] == sha(root/'results.json')
            and a['auditor_sha256'] == sha(ROOT/'scripts/report_counterexample_acquisition.py')):
        raise ValueError('complete current audit required')
    rows = a['episode_rows']
    shared = summarize([h for hs in a['shared'].values() for h in hs], [e for e in rows if e['path'].startswith('shared/')])
    arms = {}
    per_program = []
    for arm in ('adaptive', 'random'):
        search = [h for hs in a['histories'][arm].values() for h in hs[2:]]
        confirmation = [h for hs in a['confirmation'][arm].values() for h in hs]
        arms[arm] = {
            'search_only': summarize(search, [e for e in rows if e['path'].startswith('search/'+arm+'/')]),
            'confirmation': summarize(confirmation, [e for e in rows if e['path'].startswith('confirmation/'+arm+'/')])}
        retained = disappeared = emerged = selected_positive = 0
        for i, fresh in a['confirmation'][arm].items():
            old = {h['candidate']: h for h in a['histories'][arm][i]}
            for h in fresh:
                before = old[h['candidate']]
                was = bool(before['valid'] and before['score'] > 0)
                now = bool(h['valid'] and h['score'] > 0)
                selected_positive += int(was)
                retained += int(was and now)
                disappeared += int(was and not now)
                emerged += int(not was and now)
        arms[arm]['confirmation_transition'] = {
            'selected_development_counterexamples': selected_positive,
            'retained_counterexamples': retained, 'not_reproduced': disappeared,
            'new_counterexamples_on_fresh_seed': emerged}
        for i, history in a['histories'][arm].items():
            search_rows = [e for e in rows if e['path'].startswith(f'search/{arm}/p{i}/')]
            per_program.append({'arm': arm, 'program': i, 'task': read(root/'parents'/f'{i}.json')['task'],
                                'search_only': summarize(history[2:], search_rows)})
    return {'schema': 'counterexample-acquisition-analysis-v2', 'audit_sha256': sha(audit_path),
            'analysis_sha256': sha(__file__), 'totals': {k: a[k] for k in
             ('physical_attempts', 'invalid_executions', 'model_attempts', 'simulation_steps', 'state_queries')},
            'shared_initial': shared, 'arms': arms, 'per_program': per_program,
            'notes': [
                'Shared initial trials are charged once, separately from each arm\'s eighteen new paired search trials.',
                'Confirmation selects each arm\'s own development shortlist before the fresh seed; it is not a common population success-rate benchmark.',
                'Fresh-seed failures of previously successful cases are newly exposed counterexamples, not successful reproduction of development failures.',
                'A counterexample count is not a count of distinct failure mechanisms; similar perturbations may rediscover one failure.',
                'Only actual emitted monitor alarms establish detection. Unknown terminal alarm output is not silently labelled a miss.',
                'No new program or monitor was learned here; joint pair/layout/allocator evolution still requires its own experiment.',
                'Three exposed programs and one search/confirmation seed do not establish task-level generalization or statistical superiority.']}


def markdown(r):
    lines = ['# Adaptive physical counterexample acquisition', '',
             '| Arm / stage | Pairs | Counterexamples | Missed | Harmful | Uncorrected | Unnecessary repair | Steps | Queries |',
             '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    stages = [('shared initial', r['shared_initial'])] + [(a+'/'+s, ss[s]) for a, ss in r['arms'].items() for s in ('search_only', 'confirmation')]
    for name, v in stages:
        lines.append(f"| {name} | {v['pairs']} | {v['counterexample_pairs']} | {v['missed_failure']} | {v['harmful_intervention']} | {v['uncorrected_alarm']} | {v['unnecessary_repair_for_completion']} | {v['steps']} | {v['queries']} |")
    lines += ['', '| Arm | Selected development counterexamples | Retained on fresh seed | New fresh-seed counterexamples |',
              '|---|---:|---:|---:|']
    for arm, v in r['arms'].items():
        t = v['confirmation_transition']
        lines.append(f"| {arm} | {t['selected_development_counterexamples']} | {t['retained_counterexamples']} | {t['new_counterexamples_on_fresh_seed']} |")
    lines += ['', *['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f: f.write(markdown(result))
    print({'totals': result['totals'], 'arms': result['arms']})


if __name__ == '__main__': main()
