"""Export the audited development diagnostic as PNG and editable SVG."""
import argparse
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from repro.program_learning.artifacts import read, sha, write_new


def plot(analysis_path, out):
    report = read(analysis_path)
    audit_path = analysis_path.parent/'final-audit.json'
    if report['audit_sha256'] != sha(audit_path) or not read(audit_path)['audit_valid']:
        raise ValueError('matching complete diagnostic audit required')
    if report['analysis_sha256'] != sha(ROOT/'scripts/analyze_skill_probe_coverage.py'):
        raise ValueError('analysis source differs')
    out.mkdir(parents=True, exist_ok=False)
    arms = [report['arms'][name] for name in ('temporal', 'guard_feasible')]
    if any(r['status'] != 'valid_candidate' for r in arms): raise ValueError('both measured acquisition arms required')
    colors = {'temporal': '#6b7280', 'filtered': '#0072b2', 'fixed': '#d55e00', 'original': '#374151'}
    plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False,
                         'svg.fonttype': 'none', 'axes.titleweight': 'bold'})
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.5), gridspec_kw={'width_ratios': [1, 1.3, 1]})
    fig.subplots_adjust(left=.065, right=.975, top=.79, bottom=.25, wspace=.38)
    fig.suptitle('Skill acquisition: coverage and execution cost', fontsize=15, y=.96, weight='bold')
    fig.text(.5, .87, 'Audited development diagnostic · same initial program versions and probe ceiling', ha='center', color='#4b5563')
    labels = ['Temporal\nsampling', 'Guard-feasible\nsampling']
    ax = axes[0]
    applied = [r['samples_with_body'] for r in arms]; total = [r['paired_samples'] for r in arms]
    ax.bar([0, 1], applied, color=colors['filtered'], width=.55, label='Body executed')
    ax.bar([0, 1], [n-k for n, k in zip(total, applied)], bottom=applied,
           color='#e5e7eb', width=.55, label='No body execution')
    for x, yes, n in zip([0, 1], applied, total):
        ax.text(x, n+1.7, f'{yes}/{n} applied', ha='center', fontsize=10)
    ax.set(xticks=[0, 1], xticklabels=labels, ylim=(0, 63), ylabel='Single-group intervention trials')
    ax.set_title('A  Intervention coverage', loc='left', pad=12)
    ax.legend(loc='upper right', fontsize=8, frameon=False)

    ax = axes[1]
    fixed = arms[1]['fixed_execution_costs']['fixture_delivery_budget_v1']
    points = [('Original', report['original_execution_costs'], colors['original'], (5, -29)),
              ('Temporal routing', arms[0]['learned_execution_costs'], colors['temporal'], (-26, -29)),
              ('Filtered routing', arms[1]['learned_execution_costs'], colors['filtered'], (-78, 14)),
              ('Fixed delivery', fixed, colors['fixed'], (9, -30))]
    for label, r, color, offset in points:
        if r['episodes'] != 12 or r['queries']['unknown_episodes'] or r['steps']['unknown_episodes']:
            raise ValueError('complete known twelve-case costs required')
        x, y = r['queries']['known_sum'], r['successes']
        ax.scatter(x, y, s=65, color=color, zorder=3, edgecolors='white', linewidths=.8)
        ax.annotate(f'{label}\n{y}/12 · {x} queries', (x, y), xytext=offset,
                    textcoords='offset points', fontsize=8.5, color=color,
                    ha='left' if offset[0] else 'center')
    ax.set(xlim=(65, 200), ylim=(0, 12), yticks=[0, 4, 8, 10, 12],
           xlabel='Total state queries across 12 episodes', ylabel='Successful episodes (out of 12)')
    ax.set_title('B  Deployment trade-off', loc='left', pad=12)

    ax = axes[2]
    attempts = [r['native_validation_attempts'] for r in arms]
    ax.bar([0, 1], attempts, width=.55, color=[colors['temporal'], colors['filtered']])
    for x, n in enumerate(attempts): ax.text(x, n+2, str(n), ha='center', fontsize=11)
    ax.set(xticks=[0, 1], xticklabels=labels, ylim=(0, 115), ylabel='Native validation executions')
    ax.set_title('C  Acquisition + validation cost', loc='left', pad=12)
    for ax in axes:
        ax.set_axisbelow(True); ax.grid(axis='y', color='#e5e7eb', linewidth=.7)
    fig.text(.065, .095,
        '12 exposed development cases / 6 scene clusters. No held-out performance claim.\n'
        'Validation bars exclude 12 shared original runs: 192 native executions overall, zero new model calls.',
        fontsize=9, color='#4b5563', va='center')
    for suffix in ('png', 'svg'): fig.savefig(out/('coverage-and-cost.'+suffix), dpi=180, facecolor='white')
    plt.close(fig)
    write_new(out/'provenance.json', {'analysis_sha256': sha(analysis_path), 'audit_sha256': sha(audit_path),
        'plotter_sha256': sha(__file__), 'matplotlib_version': matplotlib.__version__,
        'outputs': {p.name: sha(p) for p in sorted(out.iterdir())},
        'scope': 'descriptive paired development diagnostic; no independent-sample confidence intervals'})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('analysis', type=Path); parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); plot(args.analysis.resolve(), args.out.resolve())


if __name__ == '__main__': main()
