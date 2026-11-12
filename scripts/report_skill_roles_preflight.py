"""Reconstruct API-role compilation and all native parity evidence."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.report_diagnosis_operator_factorial import Audit as NativeAudit,need
from scripts.run_skill_roles_preflight import implementation,compare,ARMS
from repro.skill_roles.compiler import compile_roles
from repro.program_learning.artifacts import read,write_new,sha,verify_seal
from repro.program_learning.budget import BudgetLedger


class NativeEvidence(NativeAudit):
    def __init__(self,out,expected_implementation):
        self.out=out;self.m=m=verify_seal(read(out/'manifest.json'))
        need(m['implementation']==expected_implementation,'implementation drift')
        for p,h in m['inputs'].items():need(sha(out/p)==h,'input drift')
        self.budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
        need(not self.budget['unsettled'],'unsettled attempts')
        self.claims={r['claim']['sha256']:r for r in self.budget['attempts']}
        need(len(self.claims)==len(self.budget['attempts']),'duplicate claims')
        self.seen=set();self.episodes=[];self.programs=set();self.expected_jobs=set()

    def finish_native(self,report):
        need(self.seen==set(self.claims),'unaccounted attempts')
        need(set(self.out.rglob('*-job.json'))==self.expected_jobs,'unaccounted jobs')
        need(report['budget']==self.budget and report['manifest_sha256']==self.m['sha256'],'terminal budget/provenance mismatch')
        need(self.budget['consumed']['model_call']==0,'unexpected model calls')
        return {'physical_attempts':len(self.episodes),'invalid_executions':sum(not e['valid'] for e in self.episodes),
            'model_attempts':0,'simulation_steps':sum(e['steps'] or 0 for e in self.episodes),'state_queries':sum(e['queries'] or 0 for e in self.episodes)}


def audit(out):
    a=NativeEvidence(out,implementation());m=a.m;report=read(out/'results.json');comparisons=[];expected_apps=set();coverage={}
    for c in m['cases']:
        parent=read(out/'parents'/f'{c["program"]}.json')
        ref={'kind':'role_interface_preflight','parent_sha256':sha(out/'parents'/f'{c["program"]}.json')};apps={}
        for arm in ARMS:
            app={'program':parent} if arm=='original' else compile_roles(parent,[],ref,{'kind':'fixed','version':0} if arm=='observed' else None)
            path=out/'applications'/arm/(c['id']+'.json');expected_apps.add(path)
            need(read(path)==app,'role compilation mismatch');apps[arm]=app
            if arm=='roles':coverage[str(c['program'])]={'task':c['task'],'source':c['source'],**{k:app['graph'][k] for k in ('static_calls','unique_skills','barriers')},'keys':sorted(app['graph']['templates'])}
        path=out/'comparisons'/(c['id']+'.json')
        if not path.exists():continue
        record=read(path);need(sha(path)==report['comparison_sha256'][c['id']],'comparison hash mismatch')
        rows={arm:a.episode(c,arm,apps[arm]['program']) for arm in ARMS}
        expected={'case':c,'rows':rows,'parity':compare(out,rows)}
        need(record==expected,'physical parity reconstruction differs');comparisons.append({'case':c,'parity':expected['parity']})
    need(read(out/'coverage.json')==coverage,'static coverage differs')
    need(set((out/'applications').rglob('*.json'))==expected_apps,'application coverage differs')
    need(set(report['comparison_sha256'])=={r['case']['id'] for r in comparisons},'comparison coverage differs')
    need(set((out/'comparisons').glob('*.json'))=={out/'comparisons'/(r['case']['id']+'.json') for r in comparisons},'unaccounted comparisons')
    complete=len(comparisons)==len(m['cases']) and all(r['parity']['valid'] for r in comparisons)
    need(report['status']==('finished' if complete else 'parity_failure'),'terminal status mismatch')
    need(report['completed_programs']==len(comparisons) and report['valid_programs']==sum(r['parity']['valid'] for r in comparisons),'terminal counts mismatch')
    return {'schema':'skill-roles-preflight-audit-v1','audit_valid':True,'complete_parity':complete,'manifest_sha256':m['sha256'],
        'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),'native_auditor_sha256':sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),
        **a.finish_native(report),'comparisons':comparisons,'episode_rows':a.episodes,'coverage':coverage,
        'scope':'atomic API-role native parity only; no learned transfer or structure efficacy claim'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    try:result=audit(args.root.resolve())
    except Exception as exc:result={'audit_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(args.out,result);print(json.dumps({k:v for k,v in result.items() if k not in ('comparisons','episode_rows','coverage')}))
    return 0 if result['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
