"""Descriptive, failure-inclusive analysis of the audited monitor factorial."""
import argparse
from collections import Counter,defaultdict
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha


def analyze(root,audit_path):
    audit=read(audit_path);manifest=read(root/'manifest.json');result=read(root/'results.json')
    assert audit['snapshot_verified'] and audit['study_terminal'] and not audit['pending_at_snapshot']
    assert audit['auditor_sha256']==sha(ROOT/'scripts/report_monitor_factorial.py')
    assert audit['manifest_sha256']==manifest['sha256']==result['manifest_sha256']
    assert audit['physical_attempts']==result['budget']['consumed']['rollout']
    assert audit['model_attempts']==result['budget']['consumed']['model_call']
    arms=list(result['scores']);matrices={arm:read(root/'matrices/evaluation'/f'{arm}.json') for arm in arms}
    episodes={e['path']:e for e in audit['episode_rows']}
    rows={};task_rows=[];interventions={};signatures={}
    for arm,matrix in matrices.items():
        metrics=defaultdict(list);counts=Counter();sigs={}
        for case,row in matrix.items():
            r=row['result'];dest=(root/row['result_path']).parent
            ev=episodes[dest.relative_to(root).as_posix()]
            assert ev['valid']==row['valid'] and ev['success']==bool(row['valid'] and r['success'])
            assert ev['steps']==r['env_steps'] and ev['queries']==r['public_state_queries']
            metrics[(r['task'],r['condition'])].append(row)
            if (dest/'allocation-summary.json').exists():counts.update(read(dest/'allocation-summary.json')['interventions'])
            sigs[case]=(sha(dest/'actions.json'),sha(dest/'final_state.json'))
        def summarize(group):
            return {'episodes':len(group),'successes':sum(bool(v['valid'] and v['result']['success']) for v in group),
                'invalid':sum(not v['valid'] for v in group),'steps':sum(v['result']['env_steps'] for v in group),
                'queries':sum(v['result']['public_state_queries'] for v in group),
                'model_calls':sum(v['result']['model_calls'] for v in group),'tokens':sum(v['result']['model_tokens'] for v in group),
                'model_request_wall_s':sum(v['model_wall_s'] or 0 for v in group),
                'summed_episode_wall_s':sum(v['result']['total_wall_s'] for v in group)}
        rows[arm]=summarize(list(matrix.values()))
        rows[arm]['conditions']={condition:summarize([v for v in matrix.values() if v['result']['condition']==condition]) for condition in ('clean','attenuation_strong')}
        for (task,condition),group in sorted(metrics.items()):task_rows.append({'arm':arm,'task':task,'condition':condition,**summarize(group)})
        interventions[arm]=dict(counts);signatures[arm]=sigs
    paired=[]
    for left,right in [('original',a) for a in arms if a!='original']+[('seed_fixed','A'),('seed_fixed','B'),('A','stack'),('B','joint'),('stack','joint'),('threshold','joint')]:
        a,b=matrices[left],matrices[right];assert set(a)==set(b)
        gains=losses=0;both=[]
        for key in a:
            sa=bool(a[key]['valid'] and a[key]['result']['success']);sb=bool(b[key]['valid'] and b[key]['result']['success'])
            gains+=int(sb and not sa);losses+=int(sa and not sb)
            if sa and sb:both.append(key)
        paired.append({'reference':left,'candidate':right,'episodes':len(a),'repairs':gains,'regressions':losses,
            'identical_actions_and_final_state':sum(signatures[left][k]==signatures[right][k] for k in a),
            'all_episode_step_difference':rows[right]['steps']-rows[left]['steps'],
            'all_episode_query_difference':rows[right]['queries']-rows[left]['queries'],
            'jointly_successful_episodes':len(both),
            'paired_success_steps':{name:sum(matrices[name][k]['result']['env_steps'] for k in both) for name in (left,right)}})
    cost_groups=defaultdict(lambda:{'physical_attempts':0,'invalid':0,'steps':0,'queries':0,'model_attempts':0,'known_tokens':0,'unknown_token_attempts':0,'model_request_wall_s':0.})
    def bucket(path):
        if path.startswith('evaluation/'):return '/'.join(path.split('/')[:2])
        if path.startswith('calibration/'):return '/'.join(path.split('/')[:2])
        if path.startswith(('development/A/','search/A/')):return 'search/A'
        if path.startswith(('development/joint/','search/joint/')):return 'search/joint'
        return 'shared_initialization'
    for e in audit['episode_rows']:
        group=cost_groups[bucket(e['path'])];group['physical_attempts']+=1;group['invalid']+=int(not e['valid'])
        group['steps']+=e['steps'] or 0;group['queries']+=e['queries'] or 0
    for model in audit['model_results']:
        group=cost_groups[bucket(model['path'])];group['model_attempts']+=1;group['model_request_wall_s']+=model['wall_s']
        group['known_tokens']+=model['tokens']['total_tokens'] if model['tokens'] else 0;group['unknown_token_attempts']+=int(model['tokens'] is None)
    report={'schema':'monitor-factorial-analysis-v1','audit_sha256':sha(audit_path),'results_sha256':sha(root/'results.json'),
        'analysis_sha256':sha(__file__),'scope':'six manipulation tasks x ten new scenes x clean/strong disturbance, 120 cases per arm; not the ten-task normal benchmark',
        'arms':rows,'per_task_condition':task_rows,'paired_comparisons':paired,'runtime_choices':interventions,'cost_groups':dict(cost_groups),
        'search_selections':{branch:read(root/'search'/branch/'selection.json') for branch in ('A','joint')},
        'calibration_selections':{arm:read(root/'calibration'/arm/'selection.json') for arm in ('B','stack','joint')},
        'historical_initialization':manifest['prior'],
        'totals':{k:audit[k] for k in ('physical_attempts','invalid_executions','model_attempts','known_tokens','unknown_token_attempts','simulation_steps','state_queries')},
        'notes':['All physical attempts and failed completions contribute to cost; no success-only deployment cost claims.',
            'Shared initialization and model fitting data are reported once physically. Available budgets differ from actual consumed budgets.',
            'Historical seed-pair generation predates this study and is linked separately; current-study totals do not erase or re-charge that prior acquisition cost.',
            'Model metadata identifies the requested/reported route, not independent model-engine attestation.',
            'Summed episode durations are not elapsed campaign time: workers overlap and machine contention is uncontrolled.',
            'Held-out scenes are learner-held-out; researcher familiarity with the benchmark remains.',
            'This fixed distribution and candidate grammar do not establish general monitor-search benefit, causal diagnosis, or real-robot safety.',
            'Adaptive perturbation search, learned placement within full joint search and broader task transfer remain separate outstanding work.']}
    return report


def markdown(r):
    t=r['totals'];lines=['# Program–monitor factorial: final descriptive results','',r['scope']+'.','',
        f"Audited **{t['physical_attempts']} physical executions**, **{t['model_attempts']} model requests**, **{t['known_tokens']:,} known tokens**; {t['invalid_executions']} invalid executions, {t['unknown_token_attempts']} requests with unknown token cost.",'',
        '| Arm | Clean | Strong disturbance | Total | Steps, all episodes | Queries | Deployment model calls | Deployment tokens |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for arm,s in r['arms'].items():
        clean=s['conditions']['clean'];strong=s['conditions']['attenuation_strong']
        lines.append(f"| {arm} | {clean['successes']}/{clean['episodes']} | {strong['successes']}/{strong['episodes']} | {s['successes']}/{s['episodes']} | {s['steps']} | {s['queries']} | {s['model_calls']} | {s['tokens']} |")
    lines.extend(['','A: independently searched execution/monitor pair under fixed checks. B: learned allocation on shared initialization. Stack: fit allocation after A selection. Joint: use allocation feedback during candidate search. Seed-fixed: shared initialization with fixed checks.','',
        '| Reference → candidate | Repairs | Regressions | Identical physical trajectories | Step difference | Query difference |',
        '|---|---:|---:|---:|---:|---:|'])
    for p in r['paired_comparisons']:
        lines.append(f"| {p['reference']} → {p['candidate']} | {p['repairs']} | {p['regressions']} | {p['identical_actions_and_final_state']}/{p['episodes']} | {p['all_episode_step_difference']:+} | {p['all_episode_query_difference']:+} |")
    lines.extend(['','Search, calibration and deployment costs are separately retained in `final-analysis.json`; all failed attempts are included. Runtime choices and every task/condition row are also retained there.','',
        'The relevant contribution test is joint versus independently combined components. Improvements over original code cannot by themselves establish joint-learning benefit.',''])
    lines.extend('- '+note for note in r['notes'])
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=analyze(a.root.resolve(),a.audit.resolve());write_new(a.out,r)
    with a.out.with_suffix('.md').open('x',encoding='utf-8',newline='\n') as f:f.write(markdown(r))
    print({'totals':r['totals'],'arms':{k:{f:v[f] for f in ('successes','episodes','queries','model_calls','tokens')} for k,v in r['arms'].items()}})


if __name__=='__main__':main()
