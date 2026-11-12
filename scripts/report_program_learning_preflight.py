"""Check full native parity, including duplicate runs and original evidence."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.program_learning.artifacts import read, write_new, sha, digest, validate_program
from repro.program_learning.protocol import validate_manifest


def need(condition, message):
    if not condition:
        raise ValueError(message)


def logical_trace(trace):
    # Only measured duration is removed. Every action argument, public state,
    # return value and exception remains part of exact primitive parity.
    result=copy.deepcopy(trace)
    for event in result:
        event.pop('wall_s',None)
    return result


def bound_evidence(folder,result):
    for name,expected in result['evidence_sha256'].items():
        path=(folder/name).resolve()
        need(path.is_relative_to(folder.resolve()),'evidence escaped attempt')
        need(sha(path)==expected,'evidence mismatch: '+name)


def audit(root):
    m=validate_manifest(root/'manifest.json')
    rows=[]; errors=[]; missing=[]; pairs={}
    for c in m['cases']:
        folder=root/c['id']
        if not (folder/'process.json').exists():
            missing.append(c['id'])
            continue
        try:
            r=read(folder/'result.json');proc=read(folder/'process.json')
            receipt=read(folder/'receipt.json');program=read(folder/'program.json')
            validate_program(program)
            need(program==read(ROOT/c['program_path']),'executed program drift')
            need(r['schema']=='program-learning-episode-v1' and r['status']=='completed' and not r['error'],'execution fault')
            need(proc['exit_code']==0 and not proc['timed_out'],'process failure')
            need(receipt=={'manifest_sha256':m['sha256'],'case_id':c['id'],
                          'result_sha256':sha(folder/'result.json')},'receipt drift')
            need(r['implementation_sha256']==digest(m['implementation']),'implementation mismatch')
            need(read(folder/'implementation.json')==m['implementation'],'implementation evidence mismatch')
            need(r['program_sha256']==program['sha256'] and r['response_sequence_sha256']==digest(program['responses']),'program identity')
            need(all(r[k]==c[k] for k in ('id','task','source','seed','condition')),'case identity')
            bound_evidence(folder,r)
            actual={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
            need(actual==set(r['evidence_sha256'])|{'result.json','process.log','process.json','receipt.json'},'unbound evidence')
            reference=ROOT/c['baseline_result_path']
            need(sha(reference)==c['baseline_result_sha256'],'baseline result drift')
            old=read(reference);bound_evidence(reference.parent,old)
            for key in ('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_sha256','scenario_sha256','success','env_steps','path_m_total','action_count','primitive_count'):
                need(r[key]==old[key],'baseline metric mismatch: '+key)
            for artifact in ('actions.json','final_state.json'):
                need(read(folder/artifact)==read(reference.parent/artifact),'exact parity: '+artifact)
            trace=read(folder/'public_trace.json')
            need(logical_trace(trace)==logical_trace(read(reference.parent/'public_trace.json')),'exact primitive trace parity')
            need(r['public_state_queries']==sum(e['name']=='view_env_state' for e in trace),'query accounting')
            need(r['env_steps']==len(read(folder/'actions.json'))<=program['max_episode_steps'],'physical step/horizon accounting')
            if r['task']=='ActiveTrack' and r['success']:
                need(r['env_steps']==500,'full tracking survival')
            dispatch=[json.loads(line) for line in (folder/'dispatch.jsonl').read_text().splitlines()]
            need(len(dispatch)==r['responses_consumed']<=len(program['responses']),'response count')
            from repro.offline.identity import digest as native_digest
            for i,d in enumerate(dispatch):
                need(d['index']==i+1 and d['source_response_sha256']==native_digest(program['responses'][i]),'dispatched original sequence')
                need(d['usage']=={'prompt_tokens':0,'completion_tokens':0,'total_tokens':0},'offline dispatch accounting')
            need(r['model_calls']==r['model_tokens']==0,'model use during parity')
            signature={a:digest(read(folder/a)) for a in ('actions.json','final_state.json')}
            signature['trace']=digest(logical_trace(trace))
            key=(c['source'],c['task'])
            need(pairs.setdefault(key,signature)==signature,'duplicate-run state mismatch')
            rows.append({'id':c['id'],'task':c['task'],'source':c['source'],
                'replicate':c['replicate'],'success':r['success'],'env_steps':r['env_steps'],
                'public_state_queries':r['public_state_queries'],
                'result_path':(folder/'result.json').relative_to(ROOT).as_posix(),
                'result_sha256':sha(folder/'result.json'),'process_sha256':sha(folder/'process.json'),
                'baseline_result_sha256':c['baseline_result_sha256']})
        except Exception as exc:
            errors.append({'id':c['id'],'error':str(exc)})
    return {'schema':'program-learning-preflight-audit-v1','planned':40,
        'audited':len(rows),'complete_valid':len(rows)==40 and not errors and not missing,
        'manifest_sha256':m['sha256'],'reporter_sha256':sha(__file__),
        'errors':errors,'missing':missing,'episodes':rows,
        'scope':'Executor parity only; none of the three learning methods is evaluated here.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True)
    args=p.parse_args();r=audit(args.root.resolve());write_new(args.out,r)
    print(json.dumps({k:r[k] for k in ('complete_valid','planned','audited','errors','missing')}))
    return 0 if r['complete_valid'] else 2


if __name__=='__main__':
    raise SystemExit(main())
