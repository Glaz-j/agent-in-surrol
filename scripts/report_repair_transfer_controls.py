"""Reconstruct frozen requests, retrieval, per-target rejection and all rollouts."""
import argparse
import ast
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.report_skill_roles_preflight import NativeEvidence,need
from scripts.report_diagnosis_operator_factorial import Audit as NativeAudit
from scripts.run_repair_transfer_controls import implementation,task_contract,PRIOR,HISTORY,BATCHES
from scripts.run_diagnosis_operator_factorial import implementation as prior_implementation
from scripts.run_monitor_factorial import pair_check
from repro.repair_transfer.proposal import ARMS,SYSTEM,tool,view,build_memory,validate_submission
from repro.program_learning.artifacts import read,write_new,sha
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.monitor_factorial.learning import fitness


def statement_ast(program):
    return [ast.dump(n,include_attributes=False) for c in python_cells(program['responses']) for n in ast.parse(c['code']).body]


class ControlAudit(NativeEvidence):
    def __init__(self,out):
        super().__init__(out,implementation())
        self.models=[];self.expected_proposals=set();self.apps={};self.generated=[]
        for p,h in self.m['external_inputs'].items():need(sha(ROOT/p)==h,'shared input drift')

    def run(self):
        out=self.out;m=self.m;report=read(out/'results.json');prior=ROOT/m['prior_study']
        audit=read(ROOT/m['prior_audit']['path'])
        need(audit['audit_valid'] and audit['complete_valid'] and audit['results_sha256']==sha(prior/'results.json'),'prior audit mismatch')
        need(audit['auditor_sha256']==sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),'prior auditor drift')
        parents={f'p{i}':read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in m['cases']})}
        cards={};interfaces={}
        for key,parent in parents.items():
            need(parent==read(prior/'parents'/(key[1:]+'.json')),'different comparison source')
            card,interface,_=task_contract(parent['task']);cards[parent['task']]=card;interfaces[card['interface']]=interface
        memory=build_memory(read(prior/'initial-operators.json')['operators'],read(ROOT/HISTORY/'learner-view.json')['verified_examples'])
        need(read(out/'task-contracts.json')==cards and read(out/'interfaces.json')==interfaces and read(out/'memory.json')==memory,'memory or contracts differ')
        need(m['arms']==list(ARMS),'arm coverage differs')
        need([(b['arm'],b['batch'],b['targets']) for b in m['batches']]==[(arm,i,[f'p{j}' for j in indices]) for arm in ARMS for i,indices in enumerate(BATCHES)],'generation schedule differs')
        generation_records={};expected_apps=set()
        for b in m['batches']:
            label=b['label'];ps={p:parents[p] for p in b['targets']};v=view(b['arm'],ps,interfaces,cards,memory);t=tool(b['targets'])
            need(read(out/'planned'/label/'view.json')==v and read(out/'planned'/label/'tool.json')==t,'retrieval/view reconstruction differs')
            value,ref=NativeAudit.proposal(self,label,SYSTEM,t,v,lambda x:validate_submission(x,ps))
            if ref:ref={**ref,'path':(ROOT/ref['path']).relative_to(out).as_posix()}
            need(sha(out/'planned'/label/'request.json')==b['request_sha256'],'planned request hash differs')
            need((out/'planned'/label/'request.json').read_bytes()==(out/'search'/label/'proposal/request.body.json').read_bytes(),'executed request differs')
            apps={}
            for pid,parent in ps.items():
                target=value['targets'][pid] if value else None
                if target and target['status']=='valid_candidate':app={'status':'generated','program':candidate_program(parent,target['candidate'],ref),'proposal_ref':ref,'target':pid}
                else:app={'status':'original_fallback','program':parent,'proposal_ref':ref,'target':pid,'reason':'individual_candidate_rejected' if value else 'request_rejected_or_failed','error_type':target['error_type'] if target else None}
                path=out/'applications'/b['arm']/(pid+'.json');expected_apps.add(path);need(read(path)==app,'per-target acceptance/fallback differs')
                self.apps[(b['arm'],pid)]=app
                apps[pid]={'path':path.relative_to(out).as_posix(),'sha256':sha(path),'status':app['status']}
                self.generated.append({'arm':b['arm'],'batch':b['batch'],'target':pid,'task':parent['task'],'status':app['status'],
                    'source_ast_equal':statement_ast(parent)==statement_ast(app['program']),'retrieved_ids':[r['id'] for r in v['targets'][pid]['retrieved']]})
            record={'batch':b,'proposal_ref':ref,'applications':apps};path=out/'generation'/label/'record.json'
            need(read(path)==record,'generation record differs');generation_records[label]=sha(path)
        plan={'generation_records':generation_records,'all_proposals_completed_before_evaluation':True}
        need(read(out/'evaluation-plan.json')==plan and report['evaluation_plan_sha256']==sha(out/'evaluation-plan.json'),'sealed deployment plan differs')
        shared=NativeEvidence(prior,prior_implementation());baseline={}
        for c in m['cases']:baseline[c['id']]=shared.episode(c,'evaluation/original',parents[f'p{c["program"]}'])
        need(read(prior/'matrices/evaluation/original.json')==baseline,'shared physical baseline differs')
        expected_old={e['path']:e for e in audit['episode_rows']}
        need(all(e==expected_old[e['path']] for e in shared.episodes),'prior audited episode differs')
        scores={};paired=[];matrices=set()
        for arm in ARMS:
            rows={c['id']:self.episode(c,'evaluation/'+arm,self.apps[(arm,f'p{c["program"]}')]['program']) for c in m['cases']}
            path=out/'matrices/evaluation'/(arm+'.json');matrices.add(path);need(read(path)==rows,'evaluation matrix differs')
            scores[arm]=fitness(rows,baseline);repairs=regressions=identical=0
            for cid,row in rows.items():
                base=baseline[cid];sa=bool(base['valid'] and base['result']['success']);sb=bool(row['valid'] and row['result']['success'])
                repairs+=int(sb and not sa);regressions+=int(sa and not sb)
                if base['valid'] and row['valid']:
                    pair_check(base['result'],row['result']);a=(prior/base['result_path']).parent;d=(out/row['result_path']).parent
                    identical+=int(all(sha(a/f)==sha(d/f) for f in ('actions.json','final_state.json')))
            paired.append({'arm':arm,'repairs':repairs,'regressions':regressions,'identical_physical_trajectories':identical})
            need(sum(e['path'].startswith('evaluation/'+arm+'/') for e in self.episodes)==160,'per-arm episode count differs')
            need(sum(r['path'].startswith('search/'+arm+'/') for r in self.models)==4,'per-arm model count differs')
        need(report['status']=='finished' and report['scores']==scores,'final scores differ')
        need(report['budget']==self.budget and report['manifest_sha256']==m['sha256'],'terminal budget/provenance differs')
        need(self.seen==set(self.claims),'unaccounted attempt')
        need(set(out.rglob('*-job.json'))==self.expected_jobs,'unexpected jobs')
        need({p.parent for p in (out/'search').rglob('claim.json')}==self.expected_proposals,'unexpected requests')
        need(set((out/'applications').rglob('*.json'))==expected_apps,'application coverage differs')
        need(set((out/'matrices').rglob('*.json'))==matrices,'matrix coverage differs')
        need(set((out/'generation').rglob('record.json'))=={out/'generation'/label/'record.json' for label in generation_records},'generation coverage differs')
        return {'schema':'repair-transfer-controls-audit-v1','audit_valid':True,'complete_valid':True,'manifest_sha256':m['sha256'],
            'results_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
            'native_auditor_sha256':sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'),'evidence_auditor_sha256':sha(ROOT/'scripts/report_skill_roles_preflight.py'),
            'physical_attempts':len(self.episodes),'invalid_executions':sum(not e['valid'] for e in self.episodes),
            'model_attempts':len(self.models),'known_tokens':sum(r['tokens']['total_tokens'] for r in self.models if r['tokens']),
            'unknown_token_attempts':sum(r['tokens'] is None for r in self.models),
            'simulation_steps':sum(e['steps'] or 0 for e in self.episodes),'state_queries':sum(e['queries'] or 0 for e in self.episodes),
            'scores':scores,'paired':paired,'generation':self.generated,'episode_rows':self.episodes,'model_results':self.models,
            'shared_baseline':{'prior_audit_sha256':sha(ROOT/m['prior_audit']['path']),'episodes_revalidated':len(shared.episodes),'charged_as_new':False},
            'scope':'post-result whole-program transfer controls; common four-call ceilings, distinct actual costs, no target feedback or online episode reasoning'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    try:result=ControlAudit(args.root.resolve()).run()
    except Exception as exc:result={'audit_valid':False,'error_type':type(exc).__name__,'message':str(exc),'auditor_sha256':sha(__file__)}
    write_new(args.out,result);print(json.dumps({k:v for k,v in result.items() if k not in ('episode_rows','model_results','generation')}))
    return 0 if result['audit_valid'] else 2


if __name__=='__main__':raise SystemExit(main())
