"""Reconstruct the skill proposal, native intervention and selection pipeline."""
import argparse
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.report_diagnosis_operator_factorial import Audit as NativeAudit,need
from scripts.run_skill_learning_pilot import implementation
from scripts.run_skill_structure_preflight import entries
from repro.program_learning.artifacts import read,write_new,sha,verify_seal,digest
from repro.program_learning.budget import BudgetLedger
from repro.skill_learning.compiler import compile_skills
from repro.skill_learning.proposal import STRUCTURE_SYSTEM,STRUCTURE_TOOL,VERSION_SYSTEM,VERSION_TOOL,validate_structures,validate_versions,template_library
from repro.skill_learning.learning import select_invocations,intervention_sample,structural_profile
from repro.skill_learning.routing import fit_router,choose_version
from repro.skill_learning.engine import policy,selection_score,select
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_factorial import pair_check


class SkillAudit(NativeAudit):
    def __init__(self,out):
        self.out=out;self.m=m=verify_seal(read(out/'manifest.json'))
        need(m['implementation']==implementation(),'implementation drift')
        for path,h in m['inputs'].items():need(sha(out/path)==h,'frozen input drift')
        for key in ('parity_audit','historical_context'):
            ref=m[key];need(sha(ROOT/ref['path'])==ref['sha256'],'shared evidence drift')
        self.budget=BudgetLedger(out/'budget',m['limits'],owner=m['budget_owner']).summary()
        need(not self.budget['unsettled'],'pending final attempts')
        self.claims={r['claim']['sha256']:r for r in self.budget['attempts']};need(len(self.claims)==len(self.budget['attempts']),'duplicate claims')
        self.seen=set();self.episodes=[];self.models=[];self.applications={};self.app_cache={};self.programs=set()
        self.expected_jobs=set();self.expected_proposals=set();self.matrices=set();self.learning_records={};self.routing_decisions=0

    def proposal(self,*args):
        value,ref=super().proposal(*args)
        # Native request auditing returns repository-relative provenance; the
        # skill engine intentionally uses study-relative proposal references.
        if ref:ref={**ref,'path':(ROOT/ref['path']).relative_to(self.out).as_posix()}
        return value,ref

    def application(self,label,p,structure,versions,pol,ref):
        path=self.out/'applications'/label/f'{p}.json';parent=read(self.out/'parents'/f'{p}.json')
        key=digest({'parent':parent,'structure':structure,'versions':versions,'policy':pol,'ref':ref})
        if key not in self.app_cache:
            try:app={'program':parent} if structure is None else compile_skills(parent,structure,versions,ref,pol)
            except Exception as exc:app={'compilation_error':type(exc).__name__}
            self.app_cache[key]=app
        app=self.app_cache[key];need(read(path)==app,'compiled skill application differs');self.applications[path]=app
        return app

    def routed_episode(self,c,label,app,pol):
        if 'program' not in app:return {'valid':False,'result':None,'model_wall_s':None,'compilation_error':True}
        row=super().episode(c,label,app['program'])
        if row['valid'] and pol is not None and pol['kind']!='none':
            events=entries((self.out/row['result_path']).parent)
            need([e['index'] for e in events]==list(range(len(events))),'noncontiguous skill invocations')
            for event in events:
                need(event['skill'] in app['graph']['templates'],'unknown executed skill')
                need(choose_version(pol,event['skill'],event['features'],event['index'])==event['version'],'runtime version choice differs')
                self.routing_decisions+=1
        return row

    def matrix(self,cases,label,structure,versions,pol,ref):
        apps={p:self.application(label,p,structure,versions,pol,ref) for p in sorted({c['program'] for c in cases})}
        rows={c['id']:self.routed_episode(c,label,apps[c['program']],pol) for c in cases}
        path=self.out/'matrices'/(label+'.json');need(read(path)==rows,'matrix differs: '+label);self.matrices.add(path)
        return rows,apps

    def fit(self,cases,label,structure,versions,ref):
        controls,apps=self.matrix(cases,label+'/observed-v0',structure,versions,{'kind':'fixed','version':0},ref)
        selected={};probes=[]
        for c in cases:
            row=controls[c['id']];available=entries((self.out/row['result_path']).parent) if row['valid'] else []
            changes=apps[c['program']].get('version_applications',{})
            available=[e for e in available if any(v['edits'] for v in changes.get(e['skill'],[])[1:])]
            selected[c['id']]=select_invocations(available,self.m['invocation_cap_per_case'])
            for event in selected[c['id']]:
                for version in range(1,len(versions)+1):
                    if not changes[event['skill']][version]['edits']:continue
                    name=f'{label}/probe-{c["id"]}-i{event["index"]}-v{version}'
                    pol={'kind':'probe','index':event['index'],'version':version}
                    app=self.application(name,c['program'],structure,versions,pol,ref)
                    row=self.routed_episode(c,name,app,pol)
                    sample,reason=intervention_sample(self.out,controls[c['id']],row,event,version,name,c['id'])
                    probes.append({'case':c['id'],'entry':event,'version':version,'row':row,'sample':sample,'excluded_reason':reason})
        need(read(self.out/'learning'/label/'invocation-selection.json')==selected,'probe allocation differs')
        samples=[p['sample'] for p in probes if p['sample'] is not None];model=fit_router(samples)
        graph_rows=[{'program':p,'graph':app['graph']} for p,app in apps.items() if 'graph' in app]
        record={'structure':structure,'versions':versions,'ref':ref,'controls':controls,'selected':selected,'probes':probes,
            'samples':samples,'model':model,'profile':structural_profile(graph_rows),
            'scope':'single-invocation full-program interventions; multiple selected invocations require independent validation'}
        need(read(self.out/'learning'/label/'record.json')==record,'competence fitting/evidence differs')
        self.learning_records[label]={'samples':len(samples),'supported_skills':len(model['models']),'profile':record['profile']}
        return record

    def run(self):
        out=self.out;m=self.m;result=read(out/'results.json')
        need(result['status']=='finished' and result['manifest_sha256']==m['sha256'] and result['budget']==self.budget,'terminal record differs')
        parents=[read(out/'parents'/f'{p}.json') for p in range(3)];context=read(out/'training-context.json')
        development=[c for c in m['cases'] if c['split']=='development'];selection=[c for c in m['cases'] if c['split']=='selection'];evaluation=[c for c in m['cases'] if c['split']=='evaluation']
        original,_=self.matrix(selection,'selection/original',None,[],None,None)
        structures,structure_ref=self.proposal('structures',STRUCTURE_SYSTEM,STRUCTURE_TOOL,
            {'context':context,'previous_structures':[],'prior_structural_feedback':[]},lambda v:validate_structures(v,parents))
        candidates={};base=selection_score(original,original,{'canonical_definition_characters':0,'cross_program_skills':0},description_weight=m['description_weight'])
        fixed_scores={'original':base};routed_scores={'original':base};interfaces=set()
        for entry in structures['structures'] if structures else []:
            sid=entry['id'];structure=entry['structure'];templates,graphs=template_library(parents,structure)
            ip=out/'interfaces'/f'{sid}.json';interfaces.add(ip)
            need(read(ip)=={'templates':templates,'graphs':graphs,'structure_ref':structure_ref},'canonical interfaces differ')
            versions,version_ref=self.proposal(sid+'/versions',VERSION_SYSTEM,VERSION_TOOL,
                {'context':context,'structure':entry,'canonical_templates':templates,'source_bindings':graphs,'retained_versions':[]},
                lambda v:validate_versions(v,templates,parents,structure))
            if versions is None:continue
            variants=versions['versions'];ref={'structure':structure_ref,'versions':version_ref,'candidate':sid}
            record=self.fit(development,sid,structure,variants,ref)
            for vi in (1,2):
                label=sid+'/fixed'+str(vi);pol={'kind':'fixed','version':vi}
                rows,_=self.matrix(selection,'selection/'+label,structure,variants,pol,ref)
                fixed_scores[label]=selection_score(rows,original,record['profile'],description_weight=m['description_weight'])
                candidates[label]={'structure':structure,'versions':variants,'policy':pol,'ref':ref}
            label=sid+'/routed';pol=policy(record['model'])
            rows,_=self.matrix(selection,'selection/'+label,structure,variants,pol,ref)
            routed_scores[label]=selection_score(rows,original,record['profile'],description_weight=m['description_weight'])
            candidates[label]={'structure':structure,'versions':variants,'policy':pol,'ref':ref}
        selections={arm:{'selected':select(scores),'scores':scores} for arm,scores in (('fixed',fixed_scores),('routed',routed_scores))}
        original_spec={'structure':None,'versions':[],'policy':None,'ref':None};plan={'original':original_spec}
        for arm,item in selections.items():plan[arm]=candidates.get(item['selected'],original_spec)
        need(read(out/'selections.json')==selections and read(out/'evaluation-plan.json')==plan,'deployment selection differs')
        original_eval,_=self.matrix(evaluation,'evaluation/original',None,[],None,None);scores={'original':fitness(original_eval,original_eval)}
        for arm in ('fixed','routed'):
            spec=plan[arm];rows,_=self.matrix(evaluation,'evaluation/'+arm,spec['structure'],spec['versions'],spec['policy'],spec['ref'])
            scores[arm]=fitness(rows,original_eval)
            for key,row in rows.items():
                if row['valid'] and original_eval[key]['valid']:pair_check(original_eval[key]['result'],row['result'])
        need(result['scores']==scores and result['selections']==selections,'held-out scores differ')
        need(self.seen==set(self.claims),'unaccounted attempt')
        for folder,expected in (('applications',set(self.applications)),('matrices',self.matrices),('interfaces',interfaces)):
            need(set((out/folder).rglob('*.json'))==expected,'unexpected '+folder+' artifact')
        need(set(out.rglob('*-job.json'))==self.expected_jobs,'unplanned native execution')
        need({p.parent for p in (out/'search').rglob('claim.json')}==self.expected_proposals,'unplanned inference')
        need(len(evaluation)==32 and len(selection)==12 and len(development)==12,'case coverage differs')
        return {'schema':'skill-learning-pilot-audit-v1','audit_valid':True,'complete_valid':True,'manifest_sha256':m['sha256'],
            'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
            'native_auditor_sha256':sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),
            'physical_attempts':len(self.episodes),'invalid_executions':sum(not e['valid'] for e in self.episodes),
            'model_attempts':len(self.models),'known_tokens':sum(r['tokens']['total_tokens'] for r in self.models if r['tokens']),
            'unknown_token_attempts':sum(r['tokens'] is None for r in self.models),
            'simulation_steps':sum(e['steps'] or 0 for e in self.episodes),'state_queries':sum(e['queries'] or 0 for e in self.episodes),
            'replayed_version_decisions':self.routing_decisions,'learning_records':self.learning_records,'scores':scores,
            'episode_rows':self.episodes,'model_results':self.models,
            'scope':'actual structure/body proposals, native single-invocation interventions, empirical competence fitting and 32-case deployment; shared-data component pilot, not independent factorial fitting or continual learning'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    try:report=SkillAudit(a.root.resolve()).run()
    except Exception as exc:report={'audit_valid':False,'complete_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(a.out,report);print(json.dumps({k:v for k,v in report.items() if k not in ('episode_rows','model_results')}))
    return 0 if report['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
