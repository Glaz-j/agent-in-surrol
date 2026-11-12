"""Failure-inclusive transfer and cost analysis after the complete native audit."""
import argparse
from collections import defaultdict
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,write_new,sha


def summarize(rows):
    return {'episodes':len(rows),'valid':sum(r['valid'] for r in rows),'successes':sum(bool(r['valid'] and r['result']['success']) for r in rows),
        'steps':sum((r['result'] or {}).get('env_steps',0) for r in rows),'queries':sum((r['result'] or {}).get('public_state_queries',0) for r in rows),
        'model_calls':sum((r['result'] or {}).get('model_calls',0) for r in rows),'model_tokens':sum((r['result'] or {}).get('model_tokens',0) for r in rows)}


def analyze(root,audit_path):
    audit=read(audit_path);result=read(root/'results.json');m=read(root/'manifest.json')
    assert audit['audit_valid'] and audit['complete_valid'] and audit['results_sha256']==sha(root/'results.json')
    assert audit['auditor_sha256']==sha(ROOT/'scripts/report_diagnosis_operator_factorial.py')
    names=('original','A','B','stack','joint','random','single_trace')
    matrices={name:read(root/'matrices/evaluation'/(name+'.json')) for name in names}
    arms={};task_rows=[];signatures={}
    training={read(root/'parents'/f'{p}.json')['task'] for p in range(3)}
    cases={c['id']:c for c in m['cases'] if c['split']=='evaluation'}
    for name,matrix in matrices.items():
        assert set(matrix)==set(cases)
        arms[name]=summarize(list(matrix.values()));sigs={}
        arms[name]['conditions']={condition:summarize([r for cid,r in matrix.items() if cases[cid]['condition']==condition]) for condition in ('clean','attenuation_strong')}
        strata=defaultdict(list);tasks=defaultdict(list)
        for cid,row in matrix.items():
            task=read(root/'parents'/f'{cases[cid]["program"]}.json')['task']
            strata['trained_task_new_program' if task in training else 'learner_new_task'].append(row)
            tasks[(task,cases[cid]['condition'])].append(row)
            dest=(root/row['result_path']).parent
            sigs[cid]=(sha(dest/'actions.json'),sha(dest/'final_state.json')) if row['valid'] else None
        arms[name]['transfer_groups']={k:summarize(v) for k,v in strata.items()}
        task_rows.extend({'arm':name,'task':t,'condition':c,**summarize(rows)} for (t,c),rows in sorted(tasks.items()))
        signatures[name]=sigs
    pairs=[]
    for left,right in [('original',n) for n in names[1:]]+[('random','A'),('single_trace','A'),('A','joint'),('B','joint'),('stack','joint')]:
        gains=losses=identical=0
        for cid in cases:
            a,b=matrices[left][cid],matrices[right][cid]
            sa=bool(a['valid'] and a['result']['success']);sb=bool(b['valid'] and b['result']['success'])
            gains+=int(sb and not sa);losses+=int(sa and not sb)
            identical+=int(signatures[left][cid] is not None and signatures[left][cid]==signatures[right][cid])
        pairs.append({'reference':left,'candidate':right,'episodes':len(cases),'repairs':gains,'regressions':losses,
            'identical_actions_and_final_state':identical,'all_episode_step_difference':arms[right]['steps']-arms[left]['steps'],
            'all_episode_query_difference':arms[right]['queries']-arms[left]['queries']})
    costs=defaultdict(lambda:{'physical_attempts':0,'invalid':0,'steps':0,'queries':0,'model_attempts':0,'known_tokens':0,'unknown_token_attempts':0})
    for e in audit['episode_rows']:
        key='/'.join(e['path'].split('/')[:2]);d=costs[key];d['physical_attempts']+=1;d['invalid']+=int(not e['valid']);d['steps']+=e['steps'] or 0;d['queries']+=e['queries'] or 0
    for call in audit['model_results']:
        key='/'.join(call['path'].split('/')[:2]);d=costs[key];d['model_attempts']+=1
        d['known_tokens']+=call['tokens']['total_tokens'] if call['tokens'] else 0;d['unknown_token_attempts']+=int(call['tokens'] is None)
    return {'schema':'diagnosis-operator-factorial-analysis-v1','audit_sha256':sha(audit_path),'results_sha256':sha(root/'results.json'),'analysis_sha256':sha(__file__),
        'arms':arms,'paired_comparisons':pairs,'per_task_condition':task_rows,'cost_groups':dict(costs),'selections':result['selections'],
        'totals':{k:audit[k] for k in ('physical_attempts','invalid_executions','model_attempts','known_tokens','unknown_token_attempts','simulation_steps','state_queries')},
        'notes':['Each arm has ten tasks by ten clean scenes, plus six manipulation tasks by ten strong-disturbance scenes.',
            'Failures remain in all cost denominators. Equal available budget ceilings are not equal consumed costs.',
            'Single-trace control predicts a choice from the shared fixed operator library; it is not unrestricted generative program repair.',
            'Training-task transfer uses new source programs; learner-new tasks do not erase researcher exposure to SurRoL.',
            'The shared historical operator library and historical feedback have prior acquisition costs outside this campaign.',
            'Direct unrestricted repair and text/full-code retrieval controls are still required; this factorial does not close the whole study.',
            'Exact AST call-rewrite grammar and finite interventions limit generality; posterior attribution is conditional on model predictions.']}


def markdown(r):
    t=r['totals'];lines=['# Active diagnosis and repair-operator evolution: factorial results','',
        f"Audited {t['physical_attempts']} native executions and {t['model_attempts']} Astra requests, {t['known_tokens']:,} known tokens. Invalid executions: {t['invalid_executions']}; unknown token attempts: {t['unknown_token_attempts']}.",'',
        '| Arm | Clean | Strong | Total | All steps | Queries |','|---|---:|---:|---:|---:|---:|']
    for arm,s in r['arms'].items():
        c=s['conditions']['clean'];d=s['conditions']['attenuation_strong']
        lines.append(f"| {arm} | {c['successes']}/{c['episodes']} | {d['successes']}/{d['episodes']} | {s['successes']}/{s['episodes']} | {s['steps']} | {s['queries']} |")
    lines+=['','A: active diagnosis with the initial operator library. B: passive operator evolution. Stack: evolve then freeze before active diagnosis. Joint: alternate evolution and active diagnosis. Random: random experiments with the initial library. Single-trace: pre-experiment prediction within that library.','',
        '| Reference → candidate | Repairs | Regressions | Identical physical trajectories | Step difference | Query difference |','|---|---:|---:|---:|---:|---:|']
    for p in r['paired_comparisons']:lines.append(f"| {p['reference']} → {p['candidate']} | {p['repairs']} | {p['regressions']} | {p['identical_actions_and_final_state']}/{p['episodes']} | {p['all_episode_step_difference']:+} | {p['all_episode_query_difference']:+} |")
    lines+=['','All task/condition rows, transfer groups, selections and separate search/selection/evaluation costs are retained in `final-analysis.json`.','',*['- '+n for n in r['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    report=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,report)
    with args.out.with_suffix('.md').open('x',encoding='utf-8',newline='\n') as f:f.write(markdown(report))
    print({'totals':report['totals'],'arms':report['arms']})


if __name__=='__main__':main()
