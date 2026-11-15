"""Compare generated body targets to skip and fixed bodies on audited pairs."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new


def analyze(root,proof):
    audit=read(proof);m=verify_seal(read(root/'manifest.json'));terminal=read(root/'results.json')
    if (not audit['complete_valid'] or audit['manifest_sha256']!=m['sha256']
            or audit['terminal_sha256']!=sha(root/'results.json')
            or audit['auditor_sha256']!=sha(ROOT/'scripts/report_recovery_policy_learning.py')):
        raise ValueError('complete unchanged primary audit required')
    plan=verify_seal(read(root/'gate-plan.json'))
    if sha(root/'gate-plan.json')!=terminal['gate_plan_sha256']:raise ValueError('learning record binding changed')
    comparisons=[];inputs={};summary={}
    for mode in ('nn','ns','sn','ss'):
        groups={}
        for body in ('fixed_simple','fixed_historical','matched_0','matched_1','unfed_0','unfed_1'):
            directory=root/'learning'/mode/body
            if sha(directory/'record.json')!=plan['training_records'][mode][body]:raise ValueError('fit record changed')
            record=read(directory/'record.json');samples=read(directory/'samples.json')
            if digest(samples)!=record['samples_sha256']:raise ValueError('audited targets changed')
            inputs[(directory/'samples.json').relative_to(ROOT).as_posix()]=sha(directory/'samples.json')
            rows={}
            for sample in samples:
                parts=sample['id'].split('/')
                if len(parts)!=5 or parts[0]!=mode or parts[3]!=record['body_sha256']:
                    raise ValueError('unexpected paired target identity')
                key='/'.join(parts[1:3])
                if key in rows:raise ValueError('duplicate scene/checkpoint')
                rows[key]=sample
            groups[body]=rows
        expected=set(groups['fixed_simple'])
        if any(set(rows)!=expected for rows in groups.values()):raise ValueError('body comparison coverage differs')
        for body in ('matched_0','matched_1','unfed_0','unfed_1'):
            rows=[]
            for key in sorted(expected):
                candidate=groups[body][key]
                fixed=[groups[name][key] for name in ('fixed_simple','fixed_historical')]
                for other in fixed:
                    if any(candidate[k]!=other[k] for k in ('cluster','features','control_result_path',
                            'control_program_sha256','physical_prefix_sha256','checkpoint_sha256','control_success')):
                        raise ValueError('candidate and fixed target do not share a paired state/control')
                best=max(0.,*(x['value'] for x in fixed))
                row={'mode':mode,'body':body,'scene_checkpoint':key,'cluster':candidate['cluster'],
                     'value':candidate['value'],'best_skip_or_fixed_value':best,'margin':candidate['value']-best,
                     'better_value':candidate['value']>best+1e-12,
                     'unique_success':bool(candidate['probe_success'] and not candidate['control_success'] and not any(x['probe_success'] for x in fixed))}
                rows.append(row);comparisons.append(row)
            summary[mode+'/'+body]={'pairs':len(rows),'positive_targets':sum(x['value']>0 for x in rows),
                'better_value_pairs':sum(x['better_value'] for x in rows),'unique_success_pairs':sum(x['unique_success'] for x in rows),
                'positive_clusters':sorted({x['cluster'] for x in rows if x['value']>0})}
    return seal({'schema':'policy-relative-training-body-comparison-v1','primary_audit_sha256':sha(proof),
        'primary_audit_path':proof.relative_to(ROOT).as_posix(),'implementation_sha256':sha(__file__),
        'manifest_sha256':m['sha256'],'sample_inputs':inputs,'comparisons':comparisons,'summary':summary,
        'new_native_attempts':0,'new_model_calls':0,
        'scope':'Retrospective pointwise diagnostic against skip and both fixed bodies. The per-point maximum is not a deployable policy or a generalization result. Value ties use 1e-12 numerical tolerance; original admission gates remain unchanged.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();report=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,report)
    print(json.dumps({'pairs':len(report['comparisons']),'summary':report['summary']}))


if __name__=='__main__':main()
