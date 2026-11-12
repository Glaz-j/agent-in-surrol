"""Reconstruct the real proposal, selection, execution and nonidentity transfer."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.report_skill_roles_preflight import NativeEvidence,need
from scripts.report_diagnosis_operator_factorial import Audit as NativeAudit
from scripts.run_skill_roles_transfer import implementation
from scripts.run_skill_structure_preflight import entries
from scripts.run_monitor_factorial import pair_check
from repro.skill_policy.proposal import SYSTEM,VERSION_TOOL,template_library,validate_versions
from repro.skill_roles.compiler import compile_roles
from repro.program_learning.artifacts import read,write_new,sha
from repro.monitor_factorial.learning import fitness,choose


class TransferAudit(NativeEvidence):
    def __init__(self,out):
        super().__init__(out,implementation())
        self.models=[];self.expected_proposals=set();self.expected_apps=set();self.expected_matrices=set();self.coverage=[]

    def matrix(self,cases,label,versions,index,ref):
        apps={}
        for i in sorted({c['program'] for c in cases}):
            parent=read(self.out/'parents'/f'{i}.json')
            try:app={'program':parent} if index==0 else compile_roles(parent,versions,ref,{'kind':'fixed','version':index})
            except Exception as exc:app={'compilation_error':type(exc).__name__}
            path=self.out/'applications'/label/f'{i}.json';self.expected_apps.add(path)
            need(read(path)==app,'compiled candidate mismatch');apps[i]=app
        rows={}
        for c in cases:
            app=apps[c['program']]
            row=self.episode(c,label,app['program']) if 'program' in app else {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
            rows[c['id']]=row
            if label.startswith('evaluation/'):
                events=entries((self.out/row['result_path']).parent) if row['valid'] and index else []
                if events:need([e['index'] for e in events]==list(range(len(events))) and all(e['version']==index for e in events),'fixed deployment dispatch differs')
                applications=app.get('version_applications',{})
                changed=sum(bool(applications[e['skill']][e['version']]['edits']) for e in events)
                graph=app.get('graph',{})
                self.coverage.append({'arm':label.split('/')[1],'case':c['id'],'task':app.get('program',{}).get('task'),
                    'logged_invocations':len(events),'nonidentity_version_invocations':changed,
                    'modified_static_sites':sum(bool(applications[s['key']][index]['edits']) for s in graph.get('sites',[])) if index else 0})
        path=self.out/'matrices'/(label+'.json');self.expected_matrices.add(path);need(read(path)==rows,'execution matrix mismatch')
        return rows

    def run(self):
        out=self.out;m=self.m;report=read(out/'results.json')
        for name in ('parity_audit','historical_context'):need(sha(ROOT/m[name]['path'])==m[name]['sha256'],'prior evidence drift')
        parents=[read(out/'parents'/f'{i}.json') for i in range(3)];templates,_=template_library(parents)
        value,ref=NativeAudit.proposal(self,'versions',SYSTEM,VERSION_TOOL,read(out/'proposal-view.json'),lambda v:validate_versions(v,templates,parents))
        if ref:ref={**ref,'path':(ROOT/ref['path']).relative_to(out).as_posix()}
        need((out/'planned-request.json').read_bytes()==(out/'search/versions/proposal/request.body.json').read_bytes(),'frozen request differs')
        versions=value['versions'] if value else []
        selection=[c for c in m['cases'] if c['split']=='selection'];evaluation=[c for c in m['cases'] if c['split']=='evaluation']
        original=self.matrix(selection,'selection/original',[],0,None);scores={'original':fitness(original,original)}
        for i,v in enumerate(versions,1):scores[v['id']]=fitness(self.matrix(selection,'selection/'+v['id'],versions,i,ref),original)
        selected=choose(scores);index=next((i for i,v in enumerate(versions,1) if v['id']==selected),0)
        plan={'selected':selected,'version':index,'versions':versions,'proposal_ref':ref,'scores':scores,'evaluation_used_for_selection':False}
        need(read(out/'evaluation-plan.json')==plan and report['plan']==plan,'selection or fallback differs')
        original=self.matrix(evaluation,'evaluation/original',[],0,None)
        modified=self.matrix(evaluation,'evaluation/selected',versions,index,ref)
        scores={'original':fitness(original,original),'selected':fitness(modified,original)}
        need(report['scores']==scores and report['status']=='finished','terminal scores differ')
        repairs=regressions=identical=0
        for cid,left in original.items():
            right=modified[cid];sa=bool(left['valid'] and left['result']['success']);sb=bool(right['valid'] and right['result']['success'])
            repairs+=int(sb and not sa);regressions+=int(sa and not sb)
            if left['valid'] and right['valid']:
                pair_check(left['result'],right['result']);a=(out/left['result_path']).parent;b=(out/right['result_path']).parent
                identical+=int(all(sha(a/f)==sha(b/f) for f in ('actions.json','final_state.json')))
        need(self.seen==set(self.claims),'unaccounted attempts')
        need(set(out.rglob('*-job.json'))==self.expected_jobs,'unaccounted native jobs')
        need(set((out/'applications').rglob('*.json'))==self.expected_apps,'application coverage differs')
        need(set((out/'matrices').rglob('*.json'))==self.expected_matrices,'matrix coverage differs')
        need({p.parent for p in (out/'search').rglob('claim.json')}==self.expected_proposals,'proposal coverage differs')
        need(report['budget']==self.budget and report['manifest_sha256']==m['sha256'],'terminal budget/provenance differs')
        return {'schema':'skill-roles-transfer-audit-v1','audit_valid':True,'complete_valid':True,'manifest_sha256':m['sha256'],
            'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
            'evidence_auditor_sha256':sha(ROOT/'scripts/report_skill_roles_preflight.py'),
            'native_auditor_sha256':sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),
            'physical_attempts':len(self.episodes),'invalid_executions':sum(not e['valid'] for e in self.episodes),
            'model_attempts':len(self.models),'known_tokens':sum(r['tokens']['total_tokens'] for r in self.models if r['tokens']),
            'unknown_token_attempts':sum(r['tokens'] is None for r in self.models),
            'simulation_steps':sum(e['steps'] or 0 for e in self.episodes),'state_queries':sum(e['queries'] or 0 for e in self.episodes),
            'selection':plan,'scores':scores,'coverage':self.coverage,'episode_rows':self.episodes,'model_results':self.models,
            'paired':{'repairs':repairs,'regressions':regressions,'identical_physical_trajectories':identical},
            'scope':'conditional skill-body transfer component; not a learned hierarchy/competence or continual-learning factorial'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    try:result=TransferAudit(args.root.resolve()).run()
    except Exception as exc:result={'audit_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(args.out,result);print(json.dumps({k:v for k,v in result.items() if k not in ('selection','coverage','episode_rows','model_results')}))
    return 0 if result['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
