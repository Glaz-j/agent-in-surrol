"""Check whether generated libraries change audited native validation behavior."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,seal,verify_seal,write_new


def analyze(root,proof):
    audit=read(proof);manifest=verify_seal(read(root/'manifest.json'));terminal=read(root/'results.json')
    if (not audit['complete_valid'] or not audit['audit_valid'] or audit['manifest_sha256']!=manifest['sha256']
            or audit['terminal_sha256']!=sha(root/'results.json')
            or audit['auditor_sha256']!=sha(ROOT/'scripts/report_recovery_policy_learning.py')):
        raise ValueError('complete unchanged primary audit required')
    comparisons=[];bound={};matrices={}
    for mode in ('nn','ns','sn','ss'):
        for library in ('fixed','matched','unfed'):
            arm=mode+'_'+library;path=root/'matrices/gate'/f'{arm}.json'
            if sha(path)!=terminal['gate_matrices'][arm]:raise ValueError('validation matrix changed')
            matrices[arm]=read(path)
        left=matrices[mode+'_fixed']
        for library in ('matched','unfed'):
            right=matrices[mode+'_'+library]
            if set(left)!=set(right):raise ValueError('paired validation cases differ')
            for cid in sorted(left):
                records=[]
                for row in (left[cid],right[cid]):
                    directory=(root/row['result_path']).parent
                    if not row['valid'] or row['result']!=read(directory/'result.json'):raise ValueError('native result changed')
                    data={}
                    for name in ('actions.json','public_trace.json','final_state.json'):
                        p=directory/name;h=sha(p)
                        if h!=row['result']['evidence_sha256'][name]:raise ValueError('native trajectory changed')
                        bound[p.relative_to(ROOT).as_posix()]=h;data[name]=read(p)
                    data['public_trace.json']=[{k:v for k,v in e.items() if k!='wall_s'} for e in data['public_trace.json']]
                    records.append(data)
                comparisons.append({'mode':mode,'library':library,'case':cid,
                    'physical_actions_equal':records[0]['actions.json']==records[1]['actions.json'],
                    'semantic_public_trace_equal':records[0]['public_trace.json']==records[1]['public_trace.json'],
                    'final_state_equal':records[0]['final_state.json']==records[1]['final_state.json']})
    counts={arm:dict(Counter(str(e['chosen']) for e in events)) for arm,events in audit['body_events'].items()}
    generated=[{'arm':arm,**e} for arm,events in audit['body_events'].items() for e in events
               if e['chosen'] is not None and e['chosen'] not in ('fixed_simple','fixed_historical')]
    flips=[x for x in audit['paired_continuation_targets'] if x['nonpositive_to_positive']]
    return seal({'schema':'policy-relative-native-behavior-comparison-v1','primary_audit_sha256':sha(proof),
        'primary_audit_path':proof.relative_to(ROOT).as_posix(),'implementation_sha256':sha(__file__),
        'manifest_sha256':manifest['sha256'],'raw_inputs':bound,'comparisons':comparisons,
        'all_generated_libraries_match_fixed_behavior':all(all(c[k] for k in ('physical_actions_equal','semantic_public_trace_equal','final_state_equal')) for c in comparisons),
        'chosen_body_counts':counts,'generated_body_events':generated,'nonpositive_to_positive_suffix_targets':flips,
        'distinct_suffix_flip_scene_checkpoints':sorted({x['pair'].rsplit('/',1)[0] for x in flips}),
        'new_model_calls':0,'new_native_attempts':0,
        'scope':'Read-only attribution on the already audited twelve validation cases per arm; not new test data or source transfer.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();report=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,report)
    print(json.dumps({'comparisons':len(report['comparisons']),'all_generated_libraries_match_fixed_behavior':report['all_generated_libraries_match_fixed_behavior'],
                      'generated_body_events':len(report['generated_body_events']),'distinct_suffix_flip_scene_checkpoints':report['distinct_suffix_flip_scene_checkpoints']}))


if __name__=='__main__':main()
