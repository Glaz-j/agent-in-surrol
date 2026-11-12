"""Report three audited source cohorts and the declared exploratory gate."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest
from repro.effect_recovery.suite import sha,validate_manifest,POLICIES


def gate(groups):
    """Never let a pooled gain hide source-specific regressions."""
    if set(groups)!={0,1,2}:
        raise ValueError('all three sources required')
    comparisons={}
    for source,rows in groups.items():
        arms={p:{(r['task'],r['seed']):r for r in rows if r['policy']==p}
              for p in ('effect_fast','recover','fusion')}
        if any(len(a)!=len([r for r in rows if r['policy']==p]) for p,a in arms.items()):
            raise ValueError('duplicate pair')
        if not arms['effect_fast'] or any(set(a)!=set(arms['effect_fast']) for a in arms.values()):
            raise ValueError('unmatched pair')
        contrasts={}
        for reference in ('recover','fusion'):
            c,r=arms['effect_fast'],arms[reference]
            shared=[k for k in c if c[k]['success'] and r[k]['success']]
            contrasts[reference]={
                'gains':[list(k) for k in sorted(c) if c[k]['success'] and not r[k]['success']],
                'regressions':[list(k) for k in sorted(c) if not c[k]['success'] and r[k]['success']],
                'shared_success_n':len(shared),
                'candidate_steps':sum(c[k]['env_steps'] for k in shared),
                'reference_steps':sum(r[k]['env_steps'] for k in shared)}
        comparisons[source]=contrasts
    checks={
      'zero_paired_regressions_vs_recover_in_each_source':all(not c['recover']['regressions'] for c in comparisons.values()),
      'zero_paired_regressions_vs_fusion_in_each_source':all(not c['fusion']['regressions'] for c in comparisons.values()),
      'at_least_one_gain_vs_fusion_outside_selected_diagnostic':any(c['fusion']['gains'] for c in comparisons.values()),
      'shared_success_steps_no_higher_than_recover_in_each_source':all(c['recover']['shared_success_n']>0 and
         c['recover']['candidate_steps']<=c['recover']['reference_steps'] for c in comparisons.values())}
    return {'checks':checks,'comparisons':comparisons,'pass':all(checks.values())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('declaration',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    declaration=read(args.declaration)
    assert declaration['sha256']==digest({k:v for k,v in declaration.items() if k!='sha256'})
    manifests={0:(ROOT/declaration['retained_source0_manifest'],declaration['retained_source0_sha256']),
               **{c['source']:(ROOT/c['manifest'],c['sha256']) for c in declaration['new_cohorts']}}
    audit_paths={0:ROOT/'results/effect-recovery-pilot-v1-20261112/final/audit.json',
                 **{s:ROOT/f'results/effect-source-pilot-v1-20261112/source{s}/audit.json' for s in (1,2)}}
    audits={};rows={};seen=set();fingerprints={};input_hashes={}
    for source,(mp,msha) in manifests.items():
        assert sha(mp)==msha
        manifest=validate_manifest(mp)
        assert manifest['source']==source
        audit=read(audit_paths[source])
        assert audit['complete_valid'] and not audit['errors'] and audit['audited']==audit['declared']==54
        assert audit['manifest_sha256']==sha(mp)
        assert audit['reporter_sha256']==sha(ROOT/'scripts/report_effect_recovery.py')
        assert {(r['task'],r['seed'],r['policy']) for r in audit['episodes']}=={
               (c['task'],c['seed'],c['policy']) for c in manifest['cases']}
        for row in audit['episodes']:
            path=ROOT/row['result_path']
            assert row['result_path'] not in seen,'duplicate physical attempt'
            seen.add(row['result_path'])
            assert sha(path)==row['result_sha256']
            assert sha(path.parent/'process.json')==row['process_sha256']
            r=read(path)
            assert r['source_seed']==source and r['success']==row['success'] and r['env_steps']==row['env_steps']
            for name,h in r['evidence_sha256'].items():
                assert sha(path.parent/name)==h,'changed raw evidence'
            key=(row['task'],row['seed']);value=(row['scene'],row['observation'])
            if key in fingerprints:
                assert fingerprints[key]==value,'cross-source scene mismatch'
            fingerprints[key]=value
        audits[source]=audit;rows[source]=audit['episodes']
        input_hashes[audit_paths[source].relative_to(ROOT).as_posix()]=sha(audit_paths[source])
    decision=gate(rows)
    decision['checks']['all_audits_complete']=True
    assert set(decision['checks'])==set(declaration['promotion_gate'])
    result={'schema':'effect-source-comparison-v1','declaration_sha256':sha(args.declaration),
      'generator_sha256':sha(Path(__file__)),'input_audits':input_hashes,
      'unique_attempts':len(seen),'new_attempts':108,'reused_attempts':54,
      'groups':{s:a['groups'] for s,a in audits.items()},'advancement_gate':decision,
      'new_physical_steps':sum(r['env_steps'] for s in (1,2) for r in rows[s]),
      'new_public_queries':sum(r['public_state_queries'] for s in (1,2) for r in rows[s]),
      'new_model_calls':0,'new_model_tokens':0,
      'full_benchmark_started':False,'scope':'development source-robustness pilot, not an independent test'}
    args.out.mkdir(parents=True,exist_ok=False)
    write_new(args.out/'comparison.json',result)
    lines=['# Three-source recovery pilot','','Three tasks × three scene seeds per source and method. All scenes are development-exposed.',
      'Source zero reuses 54 previous episodes; sources one and two add 108 episodes. The selected failure diagnostic is excluded.','',
      '| Source | Original | Recovery | Speed + recovery | Closed-motion cap | Effect recovery | Effect + speed |',
      '|---|---:|---:|---:|---:|---:|---:|']
    for s,a in audits.items():
        lines.append('| '+str(s)+' | '+' | '.join(str(a['groups'][p]['successes'])+'/9' for p in POLICIES)+' |')
    lines+=['','## Declared advancement gate','',f"**{'PASS: eligible for planning further validation' if decision['pass'] else 'NOT PASSED: do not launch the full benchmark'}**",'']
    for name,value in decision['checks'].items():
        lines.append(f'- {name}: {value}')
    lines+=['','## Effect + speed compared with recovery','',
      '| Source | Shared successes | Steps, new / recovery | Queries, new / recovery, all attempts |',
      '|---|---:|---:|---:|']
    for s,a in audits.items():
        c=decision['comparisons'][s]['recover'];g=a['groups']
        lines.append(f"| {s} | {c['shared_success_n']} | {c['candidate_steps']} / {c['reference_steps']} | {g['effect_fast']['queries']} / {g['recover']['queries']} |")
    lines+=['',f"New physical steps: {result['new_physical_steps']}; public queries: {result['new_public_queries']}; model calls/tokens: 0/0.",
      'Every arm retains the original 50-step horizon. No statistical guarantee is inferred from this small pilot.',
      'The machine-readable report retains all paired gains/regressions by source. Source construction remains charged in the historical ledger.']
    (args.out/'report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({k:result[k] for k in ('unique_attempts','new_attempts','groups','advancement_gate','new_physical_steps','new_public_queries')}))


if __name__=='__main__':
    main()
