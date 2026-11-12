"""Compare unrestricted full-program generation and retrieval with prior operators."""
import argparse
from collections import Counter, defaultdict
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha
from scripts.analyze_diagnosis_operator_factorial import summarize


def analyze(root, audit_path):
    a = read(audit_path)
    m = read(root/'manifest.json')
    prior = ROOT/m['prior_study']
    if not (a['audit_valid'] and a['complete_valid'] and a['results_sha256'] == sha(root/'results.json')
            and a['auditor_sha256'] == sha(ROOT/'scripts/report_repair_transfer_controls.py')):
        raise ValueError('complete current audit required')
    old_audit = read(ROOT/m['prior_audit']['path'])
    if old_audit['results_sha256'] != sha(prior/'results.json'): raise ValueError('prior evidence drift')
    tasks = {i: read(root/'parents'/f'{i}.json')['task'] for i in {c['program'] for c in m['cases']}}
    cases = {c['id']: {**c, 'task': tasks[c['program']]} for c in m['cases']}
    matrices = {name: read(prior/'matrices/evaluation'/(name+'.json'))
                for name in ('original', 'A', 'B', 'stack', 'joint', 'random', 'single_trace')}
    matrices.update({name: read(root/'matrices/evaluation'/(name+'.json')) for name in m['arms']})
    training_tasks = {read(prior/'parents'/f'{i}.json')['task'] for i in range(3)}
    arms = {}
    task_rows = []
    paired = []
    for name, matrix in matrices.items():
        if set(matrix) != set(cases): raise ValueError('comparison cases differ')
        s = summarize(list(matrix.values()))
        s['conditions'] = {condition: summarize([r for cid, r in matrix.items() if cases[cid]['condition'] == condition])
                           for condition in ('clean', 'attenuation_strong')}
        groups = defaultdict(list)
        tasks = defaultdict(list)
        for cid, row in matrix.items():
            task = cases[cid]['task']
            groups['trained_task_new_source' if task in training_tasks else 'learner_new_task'].append(row)
            tasks[(task, cases[cid]['condition'])].append(row)
        s['transfer_groups'] = {k: summarize(v) for k, v in groups.items()}
        arms[name] = s
        task_rows.extend({'arm': name, 'task': task, 'condition': condition, **summarize(rs)} for (task, condition), rs in sorted(tasks.items()))
    for left, right in [('original', n) for n in m['arms']] + [(n, 'B') for n in m['arms']] + [('direct', n) for n in m['arms'] if n != 'direct']:
        changes = []
        for cid in cases:
            x, y = matrices[left][cid], matrices[right][cid]
            sx = bool(x['valid'] and x['result']['success'])
            sy = bool(y['valid'] and y['result']['success'])
            if sx != sy: changes.append({'case': cid, 'task': cases[cid]['task'], 'reference_success': sx, 'candidate_success': sy})
        paired.append({'reference': left, 'candidate': right, 'repairs': sum(r['candidate_success'] for r in changes),
                       'regressions': sum(r['reference_success'] for r in changes), 'changed_cases': changes})
    costs = {}
    for arm in m['arms']:
        calls = [r for r in a['model_results'] if r['path'].startswith('search/'+arm+'/')]
        generated = [r for r in a['generation'] if r['arm'] == arm]
        costs[arm] = {'model_calls': len(calls), 'known_tokens': sum(r['tokens']['total_tokens'] if r['tokens'] else 0 for r in calls),
                      'unknown_token_attempts': sum(r['tokens'] is None for r in calls),
                      'model_request_seconds': sum(r['wall_s'] for r in calls),
                      'generation_statuses': dict(Counter(r['status'] for r in generated)),
                      'ast_unchanged_programs': sum(r['source_ast_equal'] for r in generated)}
    return {'schema': 'repair-transfer-controls-analysis-v1', 'audit_sha256': sha(audit_path), 'analysis_sha256': sha(__file__),
            'arms': arms, 'paired_comparisons': paired, 'per_task_condition': task_rows, 'new_generation_costs': costs,
            'totals': {k: a[k] for k in ('physical_attempts', 'invalid_executions', 'model_attempts', 'known_tokens',
                                        'unknown_token_attempts', 'simulation_steps', 'state_queries')},
            'notes': [
                'New arms each evaluate ten tasks x ten clean scenes plus six manipulation tasks x ten strong scenes (160, not 160 clean cases).',
                'All twelve requests were fixed before evaluation; no target feedback or runtime model repair is available.',
                'The original and previous operator arms are revalidated shared evidence, not newly charged executions.',
                'Equal four-call ceilings across new controls do not equalize tokens, historical memory-acquisition cost or the prior operator search budget.',
                'Text guidance includes short code patterns; whole-code retrieval uses the same historical examples in a different representation. These are limited adaptations, not full ASPIRE/PyRUA-REAL replications.',
                'The bank was already known to researchers when this extension was designed; it remains hidden from the model.',
                'Generation rejection/fallback, task failures and all physical costs remain included. No post-evaluation candidate selection.']}


def markdown(r):
    lines = ['# Whole-program repair and retrieval controls', '',
             '| Arm | Clean | Strong | Total | Steps | Queries |', '|---|---:|---:|---:|---:|---:|']
    for arm, v in r['arms'].items():
        c, d = v['conditions']['clean'], v['conditions']['attenuation_strong']
        lines.append(f"| {arm} | {c['successes']}/{c['episodes']} | {d['successes']}/{d['episodes']} | {v['successes']}/{v['episodes']} | {v['steps']} | {v['queries']} |")
    lines += ['', '| New control | Calls | Known tokens | Unchanged AST programs |', '|---|---:|---:|---:|']
    for arm, v in r['new_generation_costs'].items():
        lines.append(f"| {arm} | {v['model_calls']} | {v['known_tokens']} | {v['ast_unchanged_programs']} |")
    lines += ['', *['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    r = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, r)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as f: f.write(markdown(r))
    print({'totals': r['totals'], 'new_generation_costs': r['new_generation_costs']})


if __name__ == '__main__': main()
