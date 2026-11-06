"""Make descriptive figures from two concordant, complete archive reports."""
import argparse
import hashlib
import json
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--independent', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    raw = args.report.read_bytes()
    report = json.loads(raw)
    other_raw = args.independent.read_bytes()
    other = json.loads(other_raw)
    assert report['complete_valid'] is True and not report['errors']
    assert other['passed'] is True and other['strict_report_sha256'] == hashlib.sha256(raw).hexdigest()
    assert other['manifest_sha256'] == report['manifest_sha256']
    methods = ('B0', 'B2', 'B3', 'B4', 'C1', 'A1')
    tasks = ('BiPegTransfer', 'NeedleRegrasp', 'PegTransfer')
    rows = other['final_rows']
    assert len(rows) == 720
    outcomes = {(r['method'], r['task'], r['seed']): r for r in rows}
    assert len(outcomes) == 720
    expected = {(m, t, s) for m in methods for t in tasks for s in range(40)}
    assert set(outcomes) == expected
    comparison = {}
    for method in methods:
        repairs, regressions, both_fail, both_pass = [], [], [], []
        for task in tasks:
            for seed in range(40):
                original = outcomes['B0', task, seed]
                candidate = outcomes[method, task, seed]
                assert original['initial_identity'] == candidate['initial_identity']
                pair = {'task': task, 'seed': seed, 'case_id': candidate['case_id']}
                if original['success'] and candidate['success']:
                    both_pass.append(pair)
                elif original['success']:
                    regressions.append(pair)
                elif candidate['success']:
                    repairs.append(pair)
                else:
                    both_fail.append(pair)
        count = len(both_pass) + len(repairs)
        assert count == report['methods'][method]['successes']
        comparison[method] = dict(successes=count, planned=120, repairs=repairs,
                                 regressions=regressions, both_fail=both_fail,
                                 both_success_count=len(both_pass))
    generation = {}
    for method in methods[1:]:
        records = [r for r in other['generation_rows'] if r['slot_id'].rsplit('_', 2)[1] == method]
        assert len(records) == 6 and all(r['tokens'] is not None for r in records)
        generation[method] = {k: sum(r['tokens'][k] for r in records)
                              for k in ('input_tokens', 'output_tokens', 'total_tokens')}
    assert sum(v['total_tokens'] for v in generation.values()) == report['generation_cost']['tokens']['total_tokens']
    numbers = dict(schema='repair-v3-final-figure-data-v1', development_only=True,
                   independent_search_replicates=1, manifest_sha256=report['manifest_sha256'],
                   strict_report_sha256=hashlib.sha256(raw).hexdigest(),
                   independent_report_sha256=hashlib.sha256(other_raw).hexdigest(),
                   source_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   paired_changes_vs_original=comparison, generation_by_method=generation,
                   source_seed_zero=[dict(method=m, successes=sum(outcomes[m,t,0]['success'] for t in tasks), planned=3) for m in methods],
                   final_case_outcomes=[dict(method=r['method'],task=r['task'],seed=r['seed'],success=r['success']) for r in rows])
    args.out.mkdir(parents=True, exist_ok=False)
    (args.out / 'figure_numbers.json').write_text(json.dumps(numbers, indent=2) + '\n', encoding='utf-8')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    from matplotlib.patches import Patch
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.9), gridspec_kw={'width_ratios':[1,1,1.2]})
    x = list(range(6))
    successes = [comparison[m]['successes'] for m in methods]
    axes[0].bar(x, successes, color=['#777777'] + ['#3076AA'] * 5, width=.65)
    for i, n in enumerate(successes): axes[0].text(i, n + 2, str(n), ha='center', fontsize=10)
    axes[0].set(xticks=x, xticklabels=methods, ylim=(0, 130), yticks=[0,30,60,90,120], ylabel='Successful cases / 120', title='Final development performance')
    x5 = list(range(5))
    fixed = [len(comparison[m]['repairs']) for m in methods[1:]]
    broken = [len(comparison[m]['regressions']) for m in methods[1:]]
    axes[1].bar(x5, fixed, color='#21866B', width=.65, label='Original failure repaired')
    axes[1].bar(x5, [-v for v in broken], color='#C9603F', width=.65, label='Original success lost')
    for i, (a,b) in enumerate(zip(fixed,broken)):
        axes[1].text(i, a+.18, '+'+str(a), ha='center')
        axes[1].text(i, -b-.25, '-'+str(b) if b else '0', ha='center', va='top')
    axes[1].axhline(0, color='#555555', linewidth=.7)
    axes[1].set(xticks=x5, xticklabels=methods[1:], ylim=(-max(broken+[1])-1.5,max(fixed+[1])+1.5), ylabel='Paired cases vs B0', title='Repairs and regressions')
    axes[1].legend(frameon=False, loc='upper left', bbox_to_anchor=(0,-.14), fontsize=8)
    inputs = [generation[m]['input_tokens']/1000 for m in methods[1:]]
    outputs = [generation[m]['output_tokens']/1000 for m in methods[1:]]
    axes[2].bar(x5, inputs, color='#3076AA', width=.65, label='Input')
    axes[2].bar(x5, outputs, bottom=inputs, color='#8BBBD7', width=.65, label='Output')
    for i,m in enumerate(methods[1:]): axes[2].text(i, (inputs[i]+outputs[i])*1.015, format(generation[m]['total_tokens']/1000,'.1f'), ha='center', fontsize=9)
    axes[2].set(xticks=x5, xticklabels=methods[1:], ylabel='Provider-reported tokens (thousands)', title='All candidate generation cost')
    axes[2].set_ylim(0,max(a+b for a,b in zip(inputs,outputs))*1.2)
    axes[2].legend(frameon=False, fontsize=8)
    fig.suptitle('PyRUA–SurRoL code repair: one development search replicate', fontsize=14)
    fig.text(.055,.02,'3 tasks × 40 known development scenes. Six generations per method; rejected candidates included.\nGeneration bars exclude shared source-policy cost and stopped v2. No held-out or statistical superiority claim.',fontsize=9)
    fig.subplots_adjust(left=.055,right=.99,top=.82,bottom=.28,wspace=.37)
    for ext in ('png','svg'): fig.savefig(args.out / ('repair-development.'+ext), dpi=180, facecolor='white')
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(14,3.9))
    grid = [[int(outcomes[m,'PegTransfer',s]['success']) for s in range(40)] for m in methods]
    ax.imshow(grid, cmap=ListedColormap(['#C9603F','#D5E8EE']), vmin=0,vmax=1, aspect='auto', interpolation='none')
    ax.set(xticks=list(range(40)),xticklabels=list(range(40)),yticks=x,yticklabels=methods,xlabel='Development seed (seed 0 generated the shared original policy)',title='PegTransfer: every final development outcome')
    ax.tick_params(axis='x',labelsize=8)
    ax.set_xticks([i-.5 for i in range(41)],minor=True)
    ax.set_yticks([i-.5 for i in range(7)],minor=True)
    ax.grid(which='minor',color='white',linewidth=.8)
    ax.tick_params(which='minor',bottom=False,left=False)
    ax.legend(handles=[Patch(color='#D5E8EE',label='Success'),Patch(color='#C9603F',label='Failure')],loc='upper center',bbox_to_anchor=(.5,-.25),ncol=2,frameon=False)
    fig.text(.065,.02,'All methods retain the original policy on BiPegTransfer and NeedleRegrasp; their scores are reported in the full table.\nIdentical policy/case outcomes reuse the original physical artifact and are not independent repeated trials.',fontsize=9)
    fig.subplots_adjust(left=.065,right=.99,top=.85,bottom=.35)
    for ext in ('png','svg'): fig.savefig(args.out / ('pegtransfer-all-cases.'+ext),dpi=180,facecolor='white')
    plt.close(fig)
    print(json.dumps({'methods':{k:v['successes'] for k,v in comparison.items()},'total_generation_tokens':sum(v['total_tokens'] for v in generation.values()),'out':str(args.out)}))

if __name__ == '__main__': main()
