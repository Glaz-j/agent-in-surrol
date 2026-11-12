"""Join the completed original and supplemental normal cases without rerunning them."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from scripts.compare_confirmation import load_verified, summarize, totals, ARMS, ECM, TASKS, TOKEN_FIELDS, scene
from scripts.confirmation_infrastructure import usage_parts
from repro.normal_extension.protocol import validate_manifest, sha
from repro.offline.bundle import read, write_new


def need(ok,message):
    if not ok:
        raise ValueError(message)


def compare(audit_path, root):
    audit=read(audit_path)
    manifest=validate_manifest(root/'manifest.json')
    need(audit['schema']=='normal-extension-audit-v1' and audit['complete_valid'] and not audit['errors'] and not audit['missing'], 'complete extension audit required')
    need(audit['audited']==audit['valid']==audit['planned']==700, 'all 700 extension cases required')
    need(audit['manifest_sha256']==manifest['sha256'], 'extension audit manifest')
    expected={c['id']:c for c in manifest['cases']}
    need(len(audit['episodes'])==len({r['id'] for r in audit['episodes']})==700, 'duplicate extension row')
    original_audit=ROOT/'results/efficiency-recovery-20261112/confirmation-main-final-audit.json'
    old,_,_=load_verified(original_audit,ROOT/'runs/confirmation-main-v1-20261112')
    rows=[r for r in old if r['condition']=='clean' and r['policy'] in (*ARMS,'online')]
    need(len(rows)==900, '800 existing offline + 100 native normal cases')
    additions=[]
    for original in audit['episodes']:
        row=dict(original)
        need(row['id'] in expected and all(row[k]==v for k,v in expected[row['id']].items()), 'audited case differs')
        path=ROOT/row['result_path']
        need(path.resolve()==(root/row['id']/'result.json').resolve() and sha(path)==row['result_sha256'], 'audited result changed')
        result=read(path)
        need(result['accounting']['model_calls']==0 and not result['accounting']['provider_failed'], 'zero-inference extension')
        for k in ('success','env_steps','path_m_total','protocol_error'):
            need(row[k]==result[k], 'audited metric changed')
        need(row['valid_success']==(result['success'] and not result['protocol_error']), 'audited success')
        row.update({f:result['accounting'][f] for f in TOKEN_FIELDS})
        need(row['request_usage']==usage_parts(result['accounting']['model_records']), 'request usage')
        row.update({f:result[f] for f in ('startup_s','execution_s')})
        additions.append(row)
    rows+=additions
    need(len(rows)==len({r['id'] for r in rows})==1600, 'normal case union')
    fingerprints,sources={},{}
    for row in rows:
        result=read(ROOT/row['result_path'])
        fp={k:result[k] for k in ('initial_scene_sha256','initial_observation_sha256','initial_images','trajectory_sha256','scenario_sha256')}
        need(fingerprints.setdefault(scene(row),fp)==fp, 'initial states must match across sources and methods')
        identity={k:result[k] for k in ('source_bundle_sha256','source_policy_sha256')}
        need(sources.setdefault((row['source'],row['task']),identity)==identity, 'source program changed')
    groups,psm,native={},{},{}
    for source in (0,1,2):
        group=[r for r in rows if r['source']==source and r['policy'] in ARMS]
        need({(r['task'],r['seed'],r['policy']) for r in group}=={(t,s,a) for t in TASKS for s in range(1000,1010) for a in ARMS}, 'ten tasks x ten scenes x five arms required')
        groups[str(source)]=summarize(group,primary_family=True)
        psm[str(source)]=summarize([r for r in group if r['task'] not in ECM],primary_family=True)
        reference=[{**r,'source':source} for r in rows if r['policy']=='online']
        native[str(source)]=summarize(reference+[r for r in group if r['policy']=='fusion'],arms=('online','fusion'))
    return {'schema':'balanced-normal-comparison-v1','complete':True,'unique_normal_episodes':1600,
            'added_episodes':700,'scope':'Supplemental coverage after original analysis; scenes previously exposed; not a new blind test.',
            'inputs':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)} for p in (audit_path,root/'manifest.json',original_audit)],
            'groups':groups,'psm_shared_success_comparisons':psm,'native_reference_shared_views':native,
            'new_attempt_costs':totals(additions),'unique_normal_costs':totals(rows),'episodes':rows}


def render(report):
    lines=['# Balanced normal benchmark: ten tasks x ten scenes','',report['scope'],'',
           'Each source/arm has 100 scenes. Native online is the same 100 observed episodes shared across source views and charged once. The original 36-scene stress panels remain separate.','',
           '| Source | Original | Speed | Recovery | Fusion | Simple flags | Native online |',
           '|---|---:|---:|---:|---:|---:|---:|']
    for s,g in report['groups'].items():
        scores=[f"{g['arms'][a]['successes']}/100" for a in ARMS]
        scores += [f"{report['native_reference_shared_views'][s]['arms']['online']['successes']}/100"]
        lines.append('| '+s+' | '+' | '.join(scores)+' |')
    lines+=['','## Complete task breakdown','', '| Source / task | Original | Speed | Recovery | Fusion | Simple flags |','|---|---:|---:|---:|---:|---:|']
    for s,g in report['groups'].items():
        for task in sorted(TASKS):
            lines.append('| '+s+' / '+task+' | '+' | '.join(f"{g['arms'][a]['per_task'][task]['successes']}/10" for a in ARMS)+' |')
    lines+=['','## Supplemental paired contrasts','',
            'Candidate is fusion. Gains/losses retain all 100 paired scenes. Holm adjusts four contrasts separately within each source; these tests are supplemental, not a replacement for the original confirmation.','',
            '| Source | Reference | Gains / losses | Difference (pp) | 95% bootstrap CI (pp) | Holm p |',
            '|---|---|---:|---:|---|---:|']
    for s,g in report['groups'].items():
        for c in g['predeclared_four_contrasts']:
            b=c['success_task_macro_paired_bootstrap'];lo,hi=b['ci95']
            lines.append(f"| {s} | {c['reference']} | {len(c['candidate_gains'])} / {len(c['candidate_regressions'])} | {100*b['estimate']:.1f} | [{100*lo:.1f}, {100*hi:.1f}] | {c['holm_four_contrasts_p']:.5g} |")
    lines+=['','## Physical efficiency on paired successful PSM scenes','',
            '| Source | Reference | Shared successes | Reference / fusion steps | Task-macro reduction |',
            '|---|---|---:|---:|---:|']
    for s,g in report['psm_shared_success_comparisons'].items():
        for c in g['predeclared_four_contrasts']:
            ref=c['reference'];cost=c['common_success_costs'];ratio=c['common_success_task_macro_relative_step_reduction']
            lines.append(f"| {s} | {ref} | {c['common_success_n']} | {cost[ref]['env_steps']['reported_sum']} / {cost['fusion']['env_steps']['reported_sum']} | {100*ratio:.2f}% |")
    lines+=['','## Extension resources','', 'These 700 new attempts are additional to the earlier campaign, not reruns of the already completed normal cases.','', '| Resource | Added attempts |','|---|---:|']
    for field,c in report['new_attempt_costs'].items():
        lines.append(f"| {field} | {c['reported_sum']} (unknown in {c['unknown_episodes']}) |")
    lines+=['','Process times reflect concurrent resource use. ActiveTrack measures 500-step survival, with tracking metrics retained in JSON. Existing native service faults and unknown token usage remain in the shared reference. No unknown usage is set to zero.','']
    return '\n'.join(lines)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--markdown',type=Path,required=True)
    args=p.parse_args()
    r=compare(args.audit.resolve(),args.root.resolve())
    write_new(args.out,r)
    with args.markdown.open('x',encoding='utf-8',newline='\n') as f: f.write(render(r))
    print(json.dumps({s:{a:g['arms'][a]['successes'] for a in ARMS} for s,g in r['groups'].items()}))


if __name__=='__main__':
    main()
