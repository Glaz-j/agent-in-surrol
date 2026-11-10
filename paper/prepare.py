"""Build manuscript tables and figures from existing reports; no experiment calls."""
from pathlib import Path
import hashlib
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCES = [
    'results/astra-paired-200-20261107/report.json',
    'results/repair-development-v3-20261107/final/report.json',
    'results/repair-development-v3-20261107/final/paired-deltas.json',
]
paired, repair, delta = [json.loads((ROOT / p).read_text(encoding='utf-8')) for p in SOURCES]
assert paired['complete_valid'] and repair['complete_valid']
assert paired['verified_pairs'] == 100 and paired['valid_episodes'] == 200
assert repair['verified_terminal_slots'] == 30 and not repair['errors']
interfaces = paired['interfaces']
c, t = interfaces['cells'], interfaces['primitive_tools']
assert c['successes'] == t['successes'] == 99
for key, group in interfaces.items():
    episodes = [e for e in paired['episodes'] if e['interface'] == key]
    assert len(episodes) == 100 and all(e['valid'] for e in episodes)
    for k, value in group['tokens'].items():
        assert sum(e['tokens'][k] for e in episodes) == value
    for k, value in group['counts'].items():
        assert sum(e['counts'][k] for e in episodes) == value

reply_reduction = 100 * (1 - c['counts']['successful_model_replies'] / t['counts']['successful_model_replies'])
token_reduction = 100 * (1 - c['tokens']['total_tokens'] / t['tokens']['total_tokens'])
(HERE / 'numbers.tex').write_text(
    f'\\newcommand{{\\ReplyReduction}}{{{reply_reduction:.1f}}}\n'
    f'\\newcommand{{\\TokenReduction}}{{{token_reduction:.1f}}}\n', encoding='utf-8')
TASKS = ['NeedleReach', 'NeedlePick', 'GauzeRetrieve', 'PegTransfer', 'NeedleRegrasp',
         'BiPegTransfer', 'ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack']
task_rows, totals = [], {}
for task in TASKS:
    by_interface = {}
    for interface in interfaces:
        rows = [e for e in paired['episodes'] if e['task'] == task and e['interface'] == interface]
        by_interface[interface] = dict(successes=sum(e['success'] for e in rows),
            replies=sum(e['counts']['successful_model_replies'] for e in rows),
            tokens=sum(e['tokens']['total_tokens'] for e in rows))
    a, b = by_interface['cells'], by_interface['primitive_tools']
    task_rows.append(f"{task} & {a['successes']}/10 / {b['successes']}/10 & {a['replies']} & {b['replies']} & {a['tokens']/1000:,.1f} & {b['tokens']/1000:,.1f} " + r'\\')
    totals[task] = by_interface
(HERE / 'task_rows.tex').write_text('\n'.join(task_rows) + '\n', encoding='utf-8')

METHODS = ['B0', 'B2', 'B3', 'B4', 'C1', 'A1']
costs = {m: 0 for m in METHODS}
for row in repair['generation_cost']['records']:
    method = row['slot_id'].split('_')[1]
    # Provider totals are saved on each audited generation record.
    tokens = row.get('tokens')
    if tokens is None:
        raise ValueError(f'Generation usage missing: {row["slot_id"]}')
    costs[method] += tokens['total_tokens']
assert sum(costs.values()) == repair['generation_cost']['tokens']['total_tokens'] == 507516
repair_rows, repairs, regressions = [], [], []
for method in METHODS:
    result = repair['methods'][method]
    assert result['successes'] == delta['totals_out_of_120'][method]
    change = delta['comparisons_to_B0'].get(method, {'repaired': [], 'regressed': []})
    nfix, nreg = len(change['repaired']), len(change['regressed'])
    repairs.append(nfix); regressions.append(nreg)
    ns = [str(result['tasks'][task]['successes']) for task in ['BiPegTransfer', 'NeedleRegrasp', 'PegTransfer']]
    row = f"{method} & " + ' & '.join(ns) + f" & {result['successes']}/120 & "
    row += ('--- & source' if method == 'B0' else f'{nfix} / {nreg} & {costs[method]:,}')
    repair_rows.append(row + r' \\')
(HERE / 'repair_rows.tex').write_text('\n'.join(repair_rows) + '\n', encoding='utf-8')

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.spines.top': False,
                     'axes.spines.right': False, 'pdf.fonttype': 42, 'ps.fonttype': 42})
blue, gray, red = '#146B8C', '#A7B1B8', '#C75050'
fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.25), gridspec_kw={'width_ratios': [0.85, 1.25]}, layout='constrained')
labels = ['Model replies', 'Total tokens', 'State-changing calls', 'Simulator steps']
ratios = [c['counts']['successful_model_replies']/t['counts']['successful_model_replies'],
          c['tokens']['total_tokens']/t['tokens']['total_tokens'],
          c['counts']['stateful_primitive_calls']/t['counts']['stateful_primitive_calls'],
          c['counts']['env_steps']/t['counts']['env_steps']]
axes[0].barh(labels, ratios, color=[blue,blue,gray,gray], height=.55)
axes[0].axvline(1, ls='--', color='#555555', lw=.8)
axes[0].set_xlim(0,1.25); axes[0].invert_yaxis()
for i, v in enumerate(ratios): axes[0].text(v+.025,i,f'{v:.3f}',va='center',fontsize=7)
axes[0].set_xlabel('Cells / Tools'); axes[0].set_title('Same 99/100 outcome score',fontsize=9)
y = np.arange(10)
for offset, key, label, color in [(-.17,'cells','Cells',blue),(.17,'primitive_tools','Tools',gray)]:
    axes[1].barh(y+offset,[totals[x][key]['tokens']/1e6 for x in TASKS],height=.3,label=label,color=color)
axes[1].set_yticks(y,TASKS); axes[1].invert_yaxis(); axes[1].set_xlabel('Total tokens (millions)')
axes[1].legend(frameon=False,fontsize=7,loc='lower right'); axes[1].set_title('All ten tasks',fontsize=9)
(HERE/'figures').mkdir(exist_ok=True)
for ext in ['pdf','png']: fig.savefig(HERE/'figures'/f'interface.{ext}',dpi=240)
plt.close(fig)
fig, axes = plt.subplots(1,2,figsize=(7.2,2.65),layout='constrained')
scores = [repair['methods'][m]['successes'] for m in METHODS]
axes[0].bar(METHODS,scores,color=[gray]*5+[blue],width=.65)
axes[0].set_ylim(0,130); axes[0].set_ylabel('Successes / 120'); axes[0].set_title('Complete development bank',fontsize=9)
for i,v in enumerate(scores): axes[0].text(i,v+2,str(v),ha='center',fontsize=8)
x=np.arange(6)
axes[1].bar(x-.16,repairs,width=.3,color=blue,label='Repaired')
axes[1].bar(x+.16,regressions,width=.3,color=red,label='New regression')
axes[1].set_xticks(x,METHODS); axes[1].set_ylim(0,6.7); axes[1].set_yticks(range(7)); axes[1].set_ylabel('Cases relative to B0')
axes[1].legend(frameon=False,fontsize=7,ncol=2,loc='upper left'); axes[1].set_title('Improvements and regressions',fontsize=9)
for ext in ['pdf','png']: fig.savefig(HERE/'figures'/f'repair.{ext}',dpi=240)
plt.close(fig)
evidence = {'schema':'pyrua-surrol-paper-evidence-v1','release_date':'2026-11-10',
    'experiment_snapshot':'d014694ade27a75ce9d9b85c58a06f317b71e86c',
    'sources':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SOURCES},
    'paired_manifest':paired['manifest_sha256'],'repair_manifest':repair['manifest_sha256'],
    'reply_reduction_percent':reply_reduction,'token_reduction_percent':token_reduction,
    'tasks':totals,'repair_scores':delta['totals_out_of_120'],'repair_generation_tokens':costs,
    'checks':'Episode sums match paired aggregates; repair totals match independent paired deltas; generation usage sums match campaign total.',
    'new_model_requests':0,'new_simulator_runs':0}
(HERE/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'paired_episodes':200,'repair_generations':30,'reply_reduction':reply_reduction,'token_reduction':token_reduction,'generation_tokens':costs}))
