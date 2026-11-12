"""Compare all 900 new attempts with the retained 1,600-case normal baseline."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.effect_benchmark.protocol import validate_manifest,BASELINE,POLICIES,sha
from repro.offline.bundle import read,write_new
from scripts.compare_confirmation import (ARMS,ECM,TASKS,TOKEN_FIELDS,scene,totals,arm_summary,pair_effect)
from scripts.confirmation_statistics import holm
from scripts.confirmation_infrastructure import usage_parts

ALL_ARMS=(*ARMS,*POLICIES)
REFERENCES=('recover','fusion','contact_slow','effect')


def need(ok,msg):
    if not ok:raise ValueError(msg)


def compare(root,audit_path):
    m=validate_manifest(root/'manifest.json')
    audit=read(audit_path);baseline=read(ROOT/BASELINE)
    need(audit['schema']=='effect-benchmark-audit-v1' and audit['complete_valid'] and not audit['errors'] and not audit['missing'],'complete clean audit required')
    need(audit['manifest_sha256']==m['sha256'] and audit['audited']==audit['valid']==audit['planned']==900,'full 900-case audit')
    need(audit['reporter_sha256']==sha(ROOT/'scripts/report_effect_benchmark.py'),'audit reporter identity')
    need(baseline['complete'] and baseline['unique_normal_episodes']==1600,'complete balanced baseline')
    old=baseline['episodes'];new=[]
    expected={c['id']:c for c in m['cases']}
    need(len(audit['episodes'])==len({r['id'] for r in audit['episodes']})==900,'new coverage')
    for row in audit['episodes']:
        r=dict(row)
        need(r['id'] in expected and all(r[k]==v for k,v in expected[r['id']].items()),'declared case identity')
        path=ROOT/r['result_path'];result=read(path)
        need(path.resolve()==(root/r['id']/'result.json').resolve(),'result path')
        need(sha(path)==r['result_sha256'] and sha(path.parent/'process.json')==r['process_sha256'],'result/receipt identity')
        for key in ('success','env_steps','path_m_total','protocol_error'):
            need(r[key]==result[key],'audited metric changed')
        need(result['accounting']['model_calls']==0 and result['accounting']['total_tokens']==0,'offline benchmark')
        r.update({k:result['accounting'][k] for k in TOKEN_FIELDS})
        r.update({k:result[k] for k in ('startup_s','execution_s')})
        new.append(r)
    rows=old+new
    need(len(rows)==len({r['result_path'] for r in rows})==2500,'physical attempts must be unique')
    fps={};sources={}
    for r in rows:
        path=ROOT/r['result_path'];result=read(path)
        need(sha(path)==r['result_sha256'],'retained result changed')
        need(all(result[k]==r[k] for k in ('success','env_steps','path_m_total','protocol_error')),'retained metrics changed')
        for artifact,h in result['evidence_sha256'].items():
            need(sha(path.parent/artifact)==h,'raw evidence changed')
        fp={k:result[k] for k in ('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_sha256','scenario_sha256')}
        need(fps.setdefault(scene(r),fp)==fp,'cross-source/method initial state mismatch')
        if r['policy']!='online':
            identity={k:result[k] for k in ('source_bundle_sha256','source_policy_sha256')}
            need(sources.setdefault((r['source'],r['task']),identity)==identity,'source program drift')
    groups={};psm={}
    for source in (0,1,2):
        rs=[r for r in rows if r['source']==source and r['policy'] in ALL_ARMS]
        need(len(rs)==800 and {(r['task'],r['seed'],r['policy']) for r in rs}==
             {(t,k,a) for t in TASKS for k in range(1000,1010) for a in ALL_ARMS},'exact 100 scenes per arm')
        scenes=defaultdict(dict)
        for r in rs:scenes[scene(r)][r['policy']]=r
        contrasts=[pair_effect(scenes,ref,'effect_fast') for ref in REFERENCES]
        for c,p in zip(contrasts,holm([c['exact_discordance_p'] for c in contrasts])):c['holm_four_contrasts_p']=p
        groups[str(source)]={'arms':{a:arm_summary([r for r in rs if r['policy']==a]) for a in ALL_ARMS},
          'four_planned_contrasts':contrasts,
          'effect_accounting':{a:{field:sum(r.get('effect_accounting',{}).get(field,0) for r in rs if r['policy']==a)
                         for field in ('effect_probes','regrasp_attempts','regrasp_steps')} for a in POLICIES},
          'effect_outcomes':{a:{field:sum(r.get(field,0) for r in rs if r['policy']==a)
                         for field in ('missing_effect_alarms','verified_regrasp_holding','verified_regrasp_success')} for a in POLICIES}}
        ps={k:v for k,v in scenes.items() if k[0] not in ECM}
        psm[str(source)]=[pair_effect(ps,ref,'effect_fast') for ref in REFERENCES]
    native=[r for r in rows if r['policy']=='online']
    need(len(native)==100,'shared native reference is counted once')
    return {'schema':'effect-full-normal-comparison-v1','complete':True,'unique_episodes':2500,
      'added_episodes':900,'baseline_episodes':1600,'scope':'Full coverage on exposed normal scenes; not a new blind test.',
      'inputs':{p.resolve().relative_to(ROOT).as_posix():sha(p) for p in (root/'manifest.json',audit_path,ROOT/BASELINE)},
      'generator_sha256':sha(Path(__file__)),'audit_reporter_sha256':audit['reporter_sha256'],
      'groups':groups,'psm_shared_success_comparisons':psm,'native_shared_reference':arm_summary(native),
      'new_attempt_costs':totals(new),'unique_union_costs':totals(rows),'episodes':rows,
      'new_model_calls':0,'new_model_tokens':0,'full_normal_complete':True,'new_disturbance_experiments':0}


def render(r):
    lines=['# Full normal benchmark: execution-effect recovery','',r['scope'],'',
      'Each source/arm covers 10 tasks × 10 initial scenes = 100 episodes. The same 100 native-online episodes are counted once.',
      '900 new attempts join 1,600 retained baseline attempts; small pilots and the earlier disturbance panel remain separate.','',
      '| Source | Original | Speed | Recovery | Fusion | Simple flags | Closed-motion cap | Effect | Effect + speed | Native shared |',
      '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for s,g in r['groups'].items():
        lines.append('| '+s+' | '+' | '.join(str(g['arms'][a]['successes'])+'/100' for a in ALL_ARMS)+
                     f" | {r['native_shared_reference']['successes']}/100 |")
    lines+=['','## Full task breakdown','','| Source / task | Original | Speed | Recovery | Fusion | Simple flags | Closed-motion cap | Effect | Effect + speed |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for s,g in r['groups'].items():
        for t in sorted(TASKS):
            lines.append('| '+s+' / '+t+' | '+' | '.join(str(g['arms'][a]['per_task'][t]['successes'])+'/10' for a in ALL_ARMS)+' |')
    lines+=['','## Paired success contrasts','','Candidate is effect + speed. Holm adjusts the four references within each source. These post-exposure comparisons are not fresh confirmation.',
      '', '| Source | Reference | Gains / regressions | Difference, pp | Bootstrap 95% CI, pp | Holm p |','|---|---|---:|---:|---|---:|']
    for s,g in r['groups'].items():
        for c in g['four_planned_contrasts']:
            b=c['success_task_macro_paired_bootstrap'];lo,hi=b['ci95']
            lines.append(f"| {s} | {c['reference']} | {len(c['candidate_gains'])}/{len(c['candidate_regressions'])} | {100*b['estimate']:+.1f} | [{100*lo:+.1f}, {100*hi:+.1f}] | {c['holm_four_contrasts_p']:.5g} |")
    lines+=['','## PSM movement on paired shared successes','',
      '| Source | Reference | Shared successes | Steps, reference / new | Task-macro reduction | Queries, reference / new |','|---|---|---:|---:|---:|---:|']
    for s,contrasts in r['psm_shared_success_comparisons'].items():
        for c in contrasts:
            cost=c['common_success_costs'];ref=c['reference'];ratio=c['common_success_task_macro_relative_step_reduction']
            lines.append(f"| {s} | {ref} | {c['common_success_n']} | {cost[ref]['env_steps']['reported_sum']} / {cost['effect_fast']['env_steps']['reported_sum']} | {100*ratio:.2f}% | {cost[ref]['public_state_queries']['reported_sum']} / {cost['effect_fast']['public_state_queries']['reported_sum']} |")
    lines+=['','## Effect and resource accounting','',
      '| Source | New arm | Probes | Missing-effect alarms | Regrasps | Regrasp steps | Verified holding after repair | All steps | Public queries |',
      '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for s,g in r['groups'].items():
        for a in POLICIES:
            e=g['effect_accounting'][a];v=g['effect_outcomes'][a];cost=g['arms'][a]['all_attempt_costs']
            lines.append('| '+' | '.join(map(str,[s,a,e['effect_probes'],v['missing_effect_alarms'],e['regrasp_attempts'],e['regrasp_steps'],v['verified_regrasp_holding'],cost['env_steps']['reported_sum'],cost['public_state_queries']['reported_sum']]))+' |')
    lines+=['','## Every regrasp attempt','',
      'Holding is checked after the corrective motion. Final task completion is reported separately.',
      '', '| Source | Arm | Task | Scene seed | Repair steps | Verified holding | Final success | Total steps |',
      '|---|---|---|---:|---:|---:|---|---:|']
    for row in r['episodes']:
        e=row.get('effect_accounting',{})
        if e.get('regrasp_attempts',0):
            lines.append('| '+' | '.join(map(str,[row['source'],row['policy'],row['task'],row['seed'],
              e['regrasp_steps'],row['verified_regrasp_holding'],row['valid_success'],row['env_steps']]))+' |')
    lookup={(x['source'],x['task'],x['seed'],x['policy']):x for x in r['episodes'] if x['policy']!='online'}
    lines+=['','## Remaining candidate failures','',
      '| Source | Task | Scene seed | Candidate steps | Recovery success | Fusion success |',
      '|---|---|---:|---:|---|---|']
    for row in r['episodes']:
        if row['policy']=='effect_fast' and not row['valid_success']:
            key=(row['source'],row['task'],row['seed'])
            lines.append('| '+' | '.join(map(str,[*key,row['env_steps'],
              lookup[(*key,'recover')]['valid_success'],lookup[(*key,'fusion')]['valid_success']]))+' |')
    lines+=['','New attempts cost '+str(r['new_attempt_costs']['env_steps']['reported_sum'])+' environment steps and '+str(r['new_attempt_costs']['public_state_queries']['reported_sum'])+' public queries. New model requests/tokens: 0/0.',
       'Effect recovery does not add camera or dual-arm handoff recovery. ActiveTrack retains its full 500-step horizon.',
       'No timing speedup is inferred from concurrently scheduled process occupancy. Historical model costs and unknown usages remain in the retained baseline ledger.']
    return '\n'.join(lines)+'\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();r=compare(a.root,a.audit)
    a.out.mkdir(exist_ok=False,parents=True);write_new(a.out/'comparison.json',r)
    (a.out/'report.md').write_text(render(r),encoding='utf-8')
    print(json.dumps({'unique':r['unique_episodes'],'added':900,
      'scores':{s:{a:v['successes'] for a,v in g['arms'].items()} for s,g in r['groups'].items()},
      'new_costs':r['new_attempt_costs']}))


if __name__=='__main__':main()
