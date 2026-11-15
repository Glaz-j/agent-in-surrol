"""Extract audited binding/target contrasts for the next synthesis problem."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,seal,verify_seal,write_new
from repro.program_learning.analysis import python_cells
from repro.recovery_joint_state.compact import logged


def analyze(root,proof):
    audit=verify_seal(read(proof));m=verify_seal(read(root/'manifest.json'));terminal=read(root/'results.json')
    if (not audit['complete_valid'] or not audit['mechanism_comparison_valid']
            or audit['manifest_sha256']!=m['sha256'] or audit['terminal_sha256']!=sha(root/'results.json')
            or audit['auditor_sha256']!=sha(ROOT/'scripts/run_recovery_joint_state_v2.py')):
        raise ValueError('complete native mechanism audit required')
    plan=verify_seal(read(root/'probe-plan.json'))
    if sha(root/'probe-plan.json')!=terminal['probe_plan_sha256']:raise ValueError('allocation changed')
    parents={i:read(root/'parents'/f'{i}.json') for i in range(3)}
    for i in parents:
        if sha(root/'parents'/f'{i}.json')!=m['inputs'][f'parents/{i}.json']:
            raise ValueError('frozen source program changed')
    matrices={}
    for arm in m['arms']:
        path=root/'matrices'/f'{arm}.json'
        if sha(path)!=terminal['matrices'][arm]:raise ValueError('audited outcome matrix changed')
        matrices[arm]=read(path)
    cases={c['id']:c for c in m['cases']};rows=[];inputs={}
    for cid,choice in plan['selections'].items():
        selected=choice['selected']
        if selected is None:continue
        statement=selected['site']['statement'];cursor=selected['public_call_index']
        parent=parents[cases[cid]['program']]
        original=[n for cell in python_cells(parent['responses']) for n in ast.parse(cell['code']).body]
        for physical in ('skip','force'):
            records={}
            for mask in ('none','partial','full'):
                directory=root/(mask+'_'+physical)/cid
                result=read(directory/'result.json')
                if result!=matrices[mask+'_'+physical][cid]['result']:
                    raise ValueError('audited native result changed')
                for name in ('native_runtime/messages.json','public_trace.json','actions.json','final_state.json'):
                    p=directory/name;h=sha(p)
                    if h!=result['evidence_sha256'][name]:raise ValueError('audited raw evidence changed')
                    inputs[p.relative_to(ROOT).as_posix()]=h
                events=[e for e in logged(directory,'MEMORY_PATCH_EVENT') if e['statement']==statement]
                if len(events)!=1:raise ValueError('unique selected commit required')
                event=events[0];public=read(directory/'public_trace.json')
                call=public[cursor]
                if call['name']!='move_to':raise ValueError('original-move cursor changed')
                records[mask]={'event':event,'original_move_arguments':call['arguments'],
                               'success':result['success'],'steps':result['env_steps'],'queries':result['public_state_queries']}
            for mask in ('partial','full'):
                if any(records[mask]['event'][key]!=records['none']['event'][key] for key in ('before','fresh')):
                    raise ValueError('binding treatments do not share a pre-commit snapshot')
            differences={name:{mask:records[mask]['event']['after'][name] for mask in records}
                         for name in records['none']['event']['before']
                         if records['partial']['event']['after'][name]!=records['full']['event']['after'][name]}
            rows.append({'case':cid,'physical_treatment':physical,'statement':statement,
                'source_motion':ast.unparse(original[statement]),'step':selected['site']['step'],
                'partial_roots':selected['partial_roots'],'full_roots':selected['full_roots'],
                'different_post_commit_bindings':differences,
                'target_arguments_differ_partial_full':records['partial']['original_move_arguments']!=records['full']['original_move_arguments'],
                'records':records})
    return seal({'schema':'joint-state-binding-contrast-v1','primary_audit_path':proof.relative_to(ROOT).as_posix(),
        'primary_audit_sha256':sha(proof),'manifest_sha256':m['sha256'],'implementation_sha256':sha(__file__),
        'raw_inputs':inputs,'contrasts':rows,'physical_pairs':audit['physical_pairs'],
        'new_native_attempts':0,'new_model_calls':0,
        'scope':'Audited group-level binding and argument contrasts. Multiple roots can differ; this is not an isolated causal estimate for one variable, learned intent or unseen-program evidence.'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();report=analyze(args.root.resolve(),args.audit.resolve());write_new(args.out,report)
    print(json.dumps({'binding_contrasts':len(report['contrasts']),
        'target_argument_changes':sum(r['target_arguments_differ_partial_full'] for r in report['contrasts'])}))


if __name__=='__main__':main()
