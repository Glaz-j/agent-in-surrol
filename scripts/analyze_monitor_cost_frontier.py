"""Describe discrete deployment cost frontiers; never infer unseen budget policies."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new

FIELDS = {'steps': 'env_steps', 'queries': 'public_state_queries',
          'model_calls': 'model_calls', 'tokens': 'model_tokens'}


def need(value, message):
    if not value:
        raise ValueError(message)


def summarize(rows):
    rows = list(rows)
    need(rows, 'empty evaluation group')
    result = {'episodes': len(rows),
              'successes': sum(bool(r['valid'] and r.get('result') and r['result']['success']) for r in rows),
              'invalid': sum(not r['valid'] for r in rows), 'costs': {}}
    for key, field in FIELDS.items():
        values = [(r.get('result') or {}).get(field) for r in rows]
        need(all(v is None or type(v) in (int, float) and math.isfinite(v) and v >= 0 for v in values),
             'invalid measured cost: '+field)
        unknown = sum(v is None or key == 'tokens' and bool((r.get('result') or {}).get('unknown_model_costs'))
                      for v, r in zip(values, rows))
        result['costs'][key] = {'known_sum': sum(v for v in values if v is not None),
                                'unknown_episodes': unknown,
                                'mean_per_attempt': None if unknown else sum(values)/len(rows)}
    return result


def frontier(arms, dimensions):
    """Strict Pareto dominance: higher success, lower cost; retain exact ties."""
    need(arms and dimensions and set(dimensions) <= set(FIELDS), 'invalid frontier dimensions')
    need(len({r['episodes'] for r in arms.values()}) == 1, 'unequal comparison denominators')
    eligible = {name: row for name, row in arms.items()
                if all(row['costs'][key]['unknown_episodes'] == 0 for key in dimensions)}
    dominators = {}
    for name, row in eligible.items():
        dominators[name] = sorted(other for other, candidate in eligible.items() if other != name
            and candidate['successes'] >= row['successes']
            and all(candidate['costs'][key]['known_sum'] <= row['costs'][key]['known_sum'] for key in dimensions)
            and (candidate['successes'] > row['successes']
                 or any(candidate['costs'][key]['known_sum'] < row['costs'][key]['known_sum'] for key in dimensions)))
    return {'dimensions': list(dimensions), 'dominated_by': dominators,
            'frontier_arms': sorted(name for name, values in dominators.items() if not values),
            'excluded_unknown_cost': sorted(set(arms)-set(eligible)),
            'scope': 'descriptive among complete-cost arms; unknown-cost arms remain unresolved'}


def analyze(study, audit_path, analysis_path):
    inputs = {}

    def bound(path):
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        return read(path)

    manifest = verify_seal(bound(study/'manifest.json'))
    results = bound(study/'results.json')
    audit = bound(audit_path)
    analysis = bound(analysis_path)
    need(manifest['schema'] == 'monitor-factorial-v1', 'this report supports the fixed-distribution monitor study')
    need(results['status'] == 'finished' and audit['snapshot_verified'] and audit['study_terminal']
         and not audit['pending_at_snapshot'], 'terminal audited study required')
    need(audit['manifest_sha256'] == results['manifest_sha256'] == manifest['sha256'], 'manifest lineage differs')
    need(analysis['schema'] == 'monitor-factorial-analysis-v1'
         and analysis['results_sha256'] == sha(study/'results.json')
         and analysis['audit_sha256'] == sha(audit_path), 'analysis lineage differs')
    need(audit['auditor_sha256'] == sha(ROOT/'scripts/report_monitor_factorial.py')
         and analysis['analysis_sha256'] == sha(ROOT/'scripts/analyze_monitor_factorial.py'), 'audited source drift')
    cases = {c['id']: c for c in manifest['cases'] if c['split'] == 'evaluation'}
    names = list(results['scores'])
    need(set(names) == set(analysis['arms']), 'analysis arm coverage differs')
    audit_rows = {r['path']: r for r in audit['episode_rows']}
    settled = {r['receipt']['evidence_sha256'] for r in results['budget']['attempts']
               if r['claim']['kind'] == 'rollout' and r['receipt'] is not None}
    groups = {'all': {}}
    for condition in sorted({c['condition'] for c in cases.values()}):
        groups[condition] = {}
    for name in names:
        matrix = bound(study/'matrices/evaluation'/f'{name}.json')
        need(set(matrix) == set(cases), 'evaluation case coverage differs')
        for cid, row in matrix.items():
            path = (study/row['result_path']).resolve()
            path.relative_to(study)
            receipt_path = path.parent/'receipt.json'
            receipt = bound(receipt_path)
            need(sha(receipt_path) in settled and receipt == row['receipt'], 'evaluation receipt not bound to terminal ledger')
            result = bound(path)
            need(result == row['result'] and sha(path) == receipt['result_sha256'], 'evaluation result drift')
            evidence = audit_rows[path.parent.relative_to(study).as_posix()]
            need(evidence['valid'] == row['valid'] == receipt['valid']
                 and evidence['success'] == bool(row['valid'] and result['success'])
                 and evidence['steps'] == result['env_steps'] and evidence['queries'] == result['public_state_queries'],
                 'audited episode metrics differ')
            need(result['condition'] == cases[cid]['condition'], 'condition assignment differs')
            need(result['id'] == f'evaluation/{name}/{cid}'
                 and all(result[key] == cases[cid][key] for key in ('task', 'source', 'seed')),
                 'paired scene assignment differs')
        groups['all'][name] = summarize(matrix.values())
        for condition in groups:
            if condition != 'all':
                groups[condition][name] = summarize(row for cid, row in matrix.items() if cases[cid]['condition'] == condition)
        old = analysis['arms'][name]
        current = groups['all'][name]
        need(all(current[k] == old[k] for k in ('episodes', 'successes', 'invalid')), 'published completion counts differ')
        need(all(current['costs'][k]['known_sum'] == old[k] for k in FIELDS), 'published deployment costs differ')
    frontiers = {group: {**{key: frontier(arms, [key]) for key in FIELDS},
                         'joint_resources': frontier(arms, list(FIELDS))} for group, arms in groups.items()}
    return {'schema': 'monitor-discrete-cost-frontier-v1', 'input_file_sha256': inputs,
            'implementation_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
                (Path(__file__).resolve(), ROOT/'repro/program_learning/artifacts.py')},
            'groups': groups, 'frontiers': frontiers,
            'study_cost_groups': analysis['cost_groups'], 'study_totals': analysis['totals'],
            'historical_initialization': analysis['historical_initialization'],
            'new_model_requests': 0, 'new_physical_attempts': 0,
            'notes': [
                'Post-hoc discrete frontier over already evaluated methods, not a prospective policy selection or a measured budget sweep. No interpolation or significance claim.',
                'Each all-group arm contains the same 120 attempts: six manipulation tasks, ten scene seeds, clean and strong conditions. Conditions share scenes and are correlated.',
                'Failed and invalid attempts remain in completion denominators and measured costs. Costs are per attempted episode, not per successful episode.',
                'Unknown costs retain their known lower sums but are excluded from the affected frontier; complete-cost dominance is not a conclusion about excluded methods.',
                'Single-resource frontiers ignore other resource dimensions. The joint-resource frontier requires no worse success and no greater cost in every recorded dimension, with one strict improvement. Exact ties remain.',
                'Deployment plots exclude development and calibration. Disjoint study costs and historical initialization are separately retained; no equal end-to-end budget or amortized saving is inferred.',
                'Steps are simulator actions, not elapsed seconds; queries are public-state API observations, not physical camera captures; tokens are usage, not currency.',
                'These fixed-distribution results do not replace the ongoing expanded adaptive-monitor, held-out perturbation and skill studies.'
            ]}


def markdown(result):
    lines = ['# Fixed-distribution monitor: discrete deployment frontiers', '',
             '| Arm | Completed / attempted | Steps / attempt | Queries / attempt | Model calls / attempt | Tokens / attempt |',
             '|---|---:|---:|---:|---:|---:|']
    for name, row in result['groups']['all'].items():
        values = [row['costs'][key]['mean_per_attempt'] for key in FIELDS]
        shown = ['unknown' if v is None else f'{v:.3f}' for v in values]
        lines.append(f"| {name} | {row['successes']}/{row['episodes']} | {' | '.join(shown)} |")
    lines += ['', '| Group | Cost dimensions | Nondominated complete-cost arms |', '|---|---|---|']
    for group, frontiers in result['frontiers'].items():
        for key, value in frontiers.items():
            lines.append(f"| {group} | {key} | {', '.join(value['frontier_arms'])} |")
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def plot(result, destination):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    names = list(result['groups']['all'])
    colors = plt.get_cmap('tab10')
    fig, axes = plt.subplots(1, 3, figsize=(13, 5.8))

    def compact(ids):
        runs, start, end = [], ids[0], ids[0]
        for value in ids[1:]:
            if value == end+1:
                end = value
            else:
                runs.append(str(start) if start == end else f'{start}–{end}')
                start = end = value
        runs.append(str(start) if start == end else f'{start}–{end}')
        return ','.join(runs)

    for ax, key, title in zip(axes, ('steps', 'queries', 'tokens'),
                             ('Simulator steps / attempted episode', 'State queries / attempted episode', 'Model tokens / attempted episode')):
        points = defaultdict(list)
        for i, name in enumerate(names):
            row = result['groups']['all'][name]
            x = row['costs'][key]['mean_per_attempt']
            if x is not None:
                points[(x, 100*row['successes']/row['episodes'])].append(i+1)
        for (x, y), ids in points.items():
            ax.scatter([x], [y], s=60, color=colors(ids[0]-1), zorder=3)
            ax.annotate(compact(ids), (x, y), xytext=(5, 7), textcoords='offset points', fontsize=9)
        ax.set_xlabel(title, fontsize=10)
        ax.set_ylabel('Successful completion (%)')
        ax.set_ylim(0, 105)
        xs = [point[0] for point in points]
        span = max(max(xs)-min(xs), 1)
        ax.set_xlim(min(xs)-.15*span, max(xs)+.4*span)
        ax.grid(alpha=.22)
    fig.suptitle('Fixed-distribution monitor study: deployment cost and completion', fontsize=14)
    legend = '    '.join(f'{i+1}: {name}' for i, name in enumerate(names))
    fig.text(.05, .09, legend[:legend.find('5:')]+'\n'+legend[legend.find('5:'):], fontsize=10, va='top')
    fig.text(.05, .015, '120 paired attempts per arm; failures included. Coincident points share labels. Development costs excluded.', fontsize=10)
    fig.tight_layout(rect=(0, .16, 1, .94))
    with destination.open('xb') as handle:
        fig.savefig(handle, format='png', dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    directory = ROOT/'results/monitor-factorial-v1-20261112'
    result = analyze(ROOT/'runs/monitor-factorial-v1-20261112', directory/'final-audit.json', directory/'final-analysis.json')
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(markdown(result))
    plot(result, args.out.with_suffix('.png'))
    print(json.dumps({'arms': len(result['groups']['all']), 'inputs': len(result['input_file_sha256']),
                      'joint_resource_frontier': result['frontiers']['all']['joint_resources']['frontier_arms']}))


if __name__ == '__main__':
    main()
