"""Explain audited policy differences without introducing new robot trials."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.program_learning.analysis import python_cells
from repro.recovery_joint_state.compact import logged
from scripts import run_binding_candidate_screen as study
from scripts.run_recovery_refresh_probe_preflight import parity,semantic_trace


def first_difference(left,right):
    for i,(a,b) in enumerate(zip(left,right)):
        if a!=b:return i
    return min(len(left),len(right)) if len(left)!=len(right) else None


def difference_record(left,right,index):
    if index is None:return None
    return {'index':index,'left_exists':index<len(left),'right_exists':index<len(right),
            'left_sha256':digest(left[index]) if index<len(left) else None,
            'right_sha256':digest(right[index]) if index<len(right) else None}


def analyze(root,proof):
    m=study.verify(root);audit=verify_seal(read(proof));terminal=read(root/'results.json')
    if not (audit['complete_valid'] and audit['comparison_valid']
            and audit['manifest_sha256']==m['sha256']
            and audit['terminal_sha256']==sha(root/'results.json')
            and audit['auditor_sha256']==sha(ROOT/'scripts/run_binding_candidate_screen.py')):
        raise ValueError('complete valid screen audit required')
    records={(r['arm'],r['case']):r for r in audit['records']}
    matrices={};raw={};episodes={};sources={}
    for i in range(3):
        parent=read(root/'parents'/f'{i}.json')
        sources[i]=[ast.unparse(n) for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]
    for arm in m['arms']:
        path=root/'matrices'/f'{arm}.json'
        if sha(path)!=terminal['matrices'][arm]:raise ValueError('outcome matrix drift')
        matrices[arm]=read(path)
        for c in m['cases']:
            cid=c['id'];directory=root/arm/cid;r=read(directory/'result.json')
            if r!=matrices[arm][cid]['result']:raise ValueError('audited result changed')
            for p,h in r['evidence_sha256'].items():
                if sha(directory/p)!=h:raise ValueError('audited raw evidence changed')
                raw[(directory/p).relative_to(ROOT).as_posix()]=h
            if arm in ('full','open_jaw'):continue
            app=read(root/'prepared'/arm/f"{c['program']}.json")
            snapshots=logged(directory,'MEMORY_PATCH_EVENT')
            decisions=records[arm,cid]['decisions']
            if len(snapshots)!=len(decisions):raise ValueError('decision coverage differs')
            combined=[]
            for snap,decision,block in zip(snapshots,decisions,app['binding_policy']['blocks']):
                if snap['statement']!=decision['statement'] or snap['statement']!=block['statement']:
                    raise ValueError('decision order differs')
                combined.append({'snapshot':snap,'decision':decision,
                    'operations':dict(zip(block['context']['private_roots'],decision['operations']))})
            episodes[arm,cid]={'events':combined,'actions':read(directory/'actions.json'),
                'trace':semantic_trace(directory),'directory':directory,'result':r}
    comparisons=[]
    for arm in m['arms']:
        if arm in study.FIXED:continue
        for fixed in ('partial','xy'):
            for c in m['cases']:
                cid=c['id'];left=episodes[fixed,cid];right=episodes[arm,cid]
                a,b=left['events'],right['events'];op_change=None;value_change=None
                for index,(x,y) in enumerate(zip(a,b)):
                    if x['decision']['statement']!=y['decision']['statement']:
                        raise ValueError('source event alignment differs')
                    if op_change is None and x['operations']!=y['operations']:
                        op_change={'event_index':index,'statement':x['decision']['statement'],
                            'source_motion':sources[c['program']][x['decision']['statement']],
                            'left_operations':x['operations'],'right_operations':y['operations'],
                            'same_policy_input':x['decision']['input_sha256']==y['decision']['input_sha256'],
                            'same_numeric_after':x['snapshot']['after']==y['snapshot']['after']}
                    if value_change is None and x['snapshot']['after']!=y['snapshot']['after']:
                        step=x['decision']['step'];other_step=y['decision']['step']
                        before_equal=all(x['snapshot'][k]==y['snapshot'][k] for k in ('before','fresh'))
                        value_change={'event_index':index,'statement':x['decision']['statement'],
                            'source_motion':sources[c['program']][x['decision']['statement']],
                            'left_step':step,'right_step':other_step,
                            'same_before_and_fresh':before_equal,
                            'same_policy_input':x['decision']['input_sha256']==y['decision']['input_sha256'],
                            'same_physical_prefix':step==other_step and left['actions'][:step]==right['actions'][:step],
                            'changed_roots':[name for name in x['snapshot']['after']
                                             if x['snapshot']['after'][name]!=y['snapshot']['after'][name]],
                            'left_after_sha256':digest(x['snapshot']['after']),
                            'right_after_sha256':digest(y['snapshot']['after'])}
                action_index=first_difference(left['actions'],right['actions'])
                trace_index=first_difference(left['trace'],right['trace'])
                comparisons.append({'candidate':arm,'fixed':fixed,'case':cid,
                    'left_success':left['result']['success'],'right_success':right['result']['success'],
                    'left_steps':left['result']['env_steps'],'right_steps':right['result']['env_steps'],
                    'left_queries':left['result']['public_state_queries'],'right_queries':right['result']['public_state_queries'],
                    'event_counts':[len(a),len(b)],'first_operation_difference':op_change,
                    'first_numeric_write_difference':value_change,
                    'first_action_difference':difference_record(left['actions'],right['actions'],action_index),
                    'first_public_trace_difference':difference_record(left['trace'],right['trace'],trace_index),
                    'identical_trajectory':parity(right['directory'],left['directory'])})
    behavior={}
    for arm in episodes:
        name,cid=arm
        if name in study.FIXED:continue
        events=episodes[arm]['events']
        changed=sum(any(e['snapshot']['after'][key]!=e['snapshot']['before'][key]
                        for key in e['snapshot']['before']) for e in events)
        commits=sum(any(v!='keep' for v in e['operations'].values()) for e in events)
        behavior[name+'/'+cid]={'committed_sites':commits,'numerically_changed_sites':changed,
                                'no_change_commits':commits-changed}
    return seal({'schema':'binding-candidate-behavior-analysis-v1',
        'primary_audit_path':proof.relative_to(ROOT).as_posix(),'primary_audit_sha256':sha(proof),
        'manifest_sha256':m['sha256'],'implementation_sha256':sha(__file__),
        'raw_inputs':raw,'comparisons':comparisons,'deployed_behavior':behavior,
        'new_native_attempts':0,'new_model_calls':0,
        'scope':'Descriptive first divergences on audited development trajectories. The complete continuation policies may differ; this is not a single-variable causal intervention or transfer evidence.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    root=args.root.resolve();proof=args.audit.resolve();dest=args.out.resolve()
    if not root.is_relative_to(ROOT/'runs') or not proof.is_relative_to(ROOT/'results') or not dest.is_relative_to(ROOT/'results'):
        raise ValueError('repository evidence required')
    report=analyze(root,proof);write_new(dest,report)
    print(json.dumps({'paired_comparisons':len(report['comparisons']),
        'identical_trajectories':sum(r['identical_trajectory'] for r in report['comparisons']),
        'new_native_attempts':0}))


if __name__=='__main__':main()
