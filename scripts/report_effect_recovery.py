"""Audit all declared pilot attempts and report full-denominator paired outcomes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.effect_recovery.suite import validate_manifest,configuration,POLICIES,TASKS,sha
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    manifest_path=args.run/'manifest.json'
    m=validate_manifest(manifest_path)
    bundle=read(ROOT/m['source_bundle'])
    rows=[]
    errors=[]
    for case in m['cases']:
        folder=args.run/case['id']
        try:
            r=read(folder/'result.json');proc=read(folder/'process.json')
            assert proc['exit_code']==0 and not proc['timed_out'],'process failure'
            assert r['schema']=='effect-recovery-development-episode-v1'
            assert r['status']=='completed' and r['error'] is None and r['protocol_error'] is None
            assert all(r[k]==case[k] for k in ('task','seed','policy'))
            assert r['condition']=='clean' and r['split']=='development'
            assert r['configuration']==configuration(case['task'],case['policy'])
            assert r['source_bundle_sha256']==bundle['bundle_sha256']
            assert r['source_policy_sha256']==digest(bundle['policies'][case['task']])
            assert r['implementation_sha256']==digest(m['implementation'])
            assert read(folder/'implementation.json')==m['implementation']
            for name,h in r['evidence_sha256'].items():
                assert sha(folder/name)==h,'evidence changed: '+name
            actual={x.relative_to(folder).as_posix() for x in folder.rglob('*') if x.is_file()}
            assert actual==set(r['evidence_sha256'])|{'result.json','process.json','process.log'},'evidence coverage'
            accounting=r['accounting']
            assert accounting['model_calls']==0 and accounting['total_tokens']==0
            assert accounting['model_records']==[] and not accounting['provider_failed']
            assert r['max_episode_steps']==50 and 0<=r['env_steps']<=50
            actions=read(folder/'actions.json');trace=read(folder/'public_trace.json')
            assert len(actions)==r['env_steps']==r['action_count']
            assert [a['step'] for a in actions]==list(range(r['env_steps']))
            assert all(a['requested']==a['applied'] for a in actions),'unrequested perturbation'
            assert len(trace)==r['primitive_count']
            assert any(e['name']=='view_env_state' for e in trace),'public state ledger missing'
            final=read(folder/'final_state.json')[0]
            assert final['step']==r['env_steps'] and final['success']==r['success']
            effect=r.get('effect_accounting',{})
            assert effect.get('regrasp_attempts',0)<=1 and effect.get('regrasp_steps',0)<=10
            ev=[]
            if (folder/'effect_control/events.jsonl').exists():
                ev=[json.loads(line) for line in (folder/'effect_control/events.jsonl').read_text().splitlines()]
            assert sum(e['kind']=='effect_probe' for e in ev)==effect.get('effect_probes',0)
            repairs=[e for e in ev if e['kind']=='grounded_regrasp']
            assert len(repairs)==effect.get('regrasp_attempts',0)
            assert sum(e['steps'] for e in repairs)==effect.get('regrasp_steps',0)
            rows.append({**case,'success':r['success'],'env_steps':r['env_steps'],
              'path_m':r['path_m_total'],'public_state_queries':sum(e['name']=='view_env_state' for e in trace),
              'model_calls':0,'total_tokens':0,'local_retries':accounting['local_retries'],
              'effect':effect,'missed_effects':sum(e['kind']=='effect_probe' and e['missed'] for e in ev),
              'result_path':(folder/'result.json').resolve().relative_to(ROOT).as_posix(),
              'result_sha256':sha(folder/'result.json'),'process_sha256':sha(folder/'process.json'),
              'scene':r['initial_scene_sha256'],'observation':r['initial_observation_sha256']})
        except Exception as exc:
            errors.append({'case':case['id'],'error':str(exc),'type':type(exc).__name__})
    scenes={}
    for r in rows:
        key=(r['task'],r['seed'])
        value=(r['scene'],r['observation'])
        if key in scenes and scenes[key]!=value:
            errors.append({'case':r['id'],'error':'unmatched initial state'})
        scenes[key]=value
    groups={}
    for policy in POLICIES:
        rs=[r for r in rows if r['policy']==policy]
        groups[policy]={'n':len(rs),'successes':sum(r['success'] for r in rs),
          'by_task':{t:sum(r['success'] for r in rs if r['task']==t) for t in TASKS},
          'steps':sum(r['env_steps'] for r in rs),
          'queries':sum(r['public_state_queries'] for r in rs),
          'probes':sum(r['effect'].get('effect_probes',0) for r in rs),
          'missed_effects':sum(r['missed_effects'] for r in rs),
          'repairs':sum(r['effect'].get('regrasp_attempts',0) for r in rs),
          'repair_steps':sum(r['effect'].get('regrasp_steps',0) for r in rs)}
    pairs=[]
    for candidate,reference in [('effect','recover'),('effect_fast','fusion'),('effect_fast','contact_slow')]:
        c={(r['task'],r['seed']):r for r in rows if r['policy']==candidate}
        ref={(r['task'],r['seed']):r for r in rows if r['policy']==reference}
        common=sorted(set(c)&set(ref))
        successful=[k for k in common if c[k]['success'] and ref[k]['success']]
        pairs.append({'candidate':candidate,'reference':reference,'n':len(common),
          'gains':[k for k in common if c[k]['success'] and not ref[k]['success']],
          'regressions':[k for k in common if not c[k]['success'] and ref[k]['success']],
          'shared_success_n':len(successful),'shared_steps_candidate':sum(c[k]['env_steps'] for k in successful),
          'shared_steps_reference':sum(ref[k]['env_steps'] for k in successful)})
    result={'schema':'effect-recovery-pilot-audit-v2','reporter_sha256':sha(Path(__file__)),'manifest_sha256':sha(manifest_path),
      'declared':len(m['cases']),'audited':len(rows),'errors':errors,
      'complete_valid':not errors and len(rows)==len(m['cases']),
      'groups':groups,'pairs':pairs,'episodes':rows,
      'new_model_calls':0,'new_model_tokens':0,'source_construction':'separately retained historical cost',
      'scope':'selected development scenes; no significance or full-benchmark claim','panel':m.get('panel','initial-pilot')}
    args.out.mkdir(parents=True,exist_ok=False)
    write_new(args.out/'audit.json',result)
    n_per_arm=len(m['cases'])//len(POLICIES)
    n_per_task=n_per_arm//len(TASKS)
    lines=['# Execution-effect recovery pilot','','All scenes are development-exposed. This is a selected three-task pilot, not the full benchmark.',
      '',f"Audited {len(rows)}/{len(m['cases'])}; errors: {len(errors)}.",'',
      f'| Method | Success / {n_per_arm} | Gauze / {n_per_task} | NeedlePick / {n_per_task} | PegTransfer / {n_per_task} | All steps | State queries | Probes | Repairs | Repair steps |',
      '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for policy,g in groups.items():
        lines.append('| '+' | '.join(map(str,[policy,g['successes'],*[g['by_task'][t] for t in TASKS],g['steps'],g['queries'],g['probes'],g['repairs'],g['repair_steps']]))+' |')
    lines+=['','## Paired comparisons','', '| Candidate / reference | Gains | Regressions | Shared successes | Steps, candidate / reference |',
            '|---|---:|---:|---:|---:|']
    for v in pairs:
        lines.append(f"| {v['candidate']} / {v['reference']} | {len(v['gains'])} | {len(v['regressions'])} | {v['shared_success_n']} | {v['shared_steps_candidate']} / {v['shared_steps_reference']} |")
    lines+=['','Total execution steps: '+str(sum(r['env_steps'] for r in rows))+'. New model requests/tokens: 0/0.',
      'Historical source-program construction remains charged separately. All attempts use the same 50-step horizon.',
      'Raw traces, implementation identities and process receipts are bound by the audit. No failed attempt is replaced.']
    (args.out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('declared','audited','errors','complete_valid','groups','pairs')}))
    if not result['complete_valid']:
        raise SystemExit(2)


if __name__=='__main__':
    main()
