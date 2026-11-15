"""Acquire cells-only native source episodes without altering paired protocols."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.paired import suite
from repro.paired.process_watchdog import run_process
from scripts.report_paired_suite import audit_episode,usage,TOKENS
from scripts.run_recovery_fixed_pool import published

PROTOCOL=ROOT/'docs/recovery-fresh-source-acquisition-v1.md'
SCREEN=ROOT/'runs/recovery-binding-candidate-screen-v1-20261116'
PROOF=ROOT/'results/recovery-binding-candidate-screen-v1-20261116/final-audit.json'
TASKS=('NeedlePick','PegTransfer','BiPegTransfer')
SEEDS=(4100,4101)
SCHEMA='native-recovery-source-cells-v1'


def implementation():
    return {'native':suite.source_identity(ROOT),'environment':suite.runtime_environment(),
        'collector':{p.relative_to(ROOT).as_posix():sha(p) for p in
            (Path(__file__),ROOT/'scripts/report_paired_suite.py',ROOT/'scripts/report_astra_suite.py')}}


def config():
    return {'model':'gpt-6-astra','model_reply_budget':40,'reasoning':'high','max_tokens':8192,
        'feedback':'pure','images':'on-demand','budget_s':600,'bimanual_budget_s':1200,
        'outer_grace_s':120,'base_url':'http://127.0.0.1:18317/v1','api_key_env':'PYRUA_SOURCE_API_KEY',
        'correction_version':suite.CORRECTION_VERSION,'fake':False,'tool_choice':'required','nudges':0,
        'interface_call_ceiling':None,'scheduling':'task_seed_cells_only','jobs':1,
        'runtime_environment':suite.runtime_environment()}


def cases(configuration):
    return [c for c in suite.make_plan(list(TASKS),list(SEEDS),configuration) if c['interface']=='cells']


def proof():
    result=verify_seal(read(PROOF));m=verify_seal(read(SCREEN/'manifest.json'))
    if not (result['complete_valid'] and result['comparison_valid']
            and result['manifest_sha256']==m['sha256'] and result['terminal_sha256']==sha(SCREEN/'results.json')
            and result['auditor_sha256']==sha(ROOT/'scripts/run_binding_candidate_screen.py')):
        raise ValueError('complete prior native screen required')
    return result


def seed_inventory():
    files={};collisions=[]
    def walk(value,path,field=''):
        if isinstance(value,dict):
            for key,item in value.items():walk(item,path,field+'/'+key)
        elif isinstance(value,list):
            for index,item in enumerate(value):walk(item,path,field+'/'+str(index))
        elif type(value) is int and value in SEEDS:
            collisions.append({'path':path,'field':field,'value':value})
    for path in sorted((ROOT/'runs').glob('*/manifest.json')):
        relative=path.relative_to(ROOT).as_posix();files[relative]=sha(path)
        walk(read(path),relative)
    if collisions:raise ValueError('proposed source seed already appears in a prior manifest')
    return {'scope':'All top-level run manifests; exact integer occurrences, including nested plan fields.',
            'seeds':list(SEEDS),'checked_manifests':files,'collisions':collisions}


def prepare(out):
    prior=proof();cfg=config();identity={'config':cfg,'planned_cells':cases(cfg),'sources':suite.source_identity(ROOT)}
    reservation=seed_inventory()
    out.mkdir(parents=True,exist_ok=False)
    write_new(out/'seed-reservation-check.json',reservation)
    external=[PROTOCOL,PROOF,SCREEN/'manifest.json',SCREEN/'results.json']
    write_new(out/'manifest.json',seal({'schema':SCHEMA,'identity':identity,'identity_sha256':digest(identity),
        'implementation':implementation(),'inputs':{'seed-reservation-check.json':sha(out/'seed-reservation-check.json')},
        'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'native_source_attempts':6,'valid_reply_ceiling':240,'recovery_evaluations':0,
        'preceding_candidate_gates':prior['gates'],
        'scope':'New development source acquisition; no method admission, final transfer test or independent recovery-search replication.'}))
    print(json.dumps({'native_source_attempts':6,'valid_reply_ceiling':240,'recovery_evaluations':0}))


def verify(out):
    m=verify_seal(read(out/'manifest.json'))
    if m['schema']!=SCHEMA or m['implementation']!=implementation():raise ValueError('source implementation drift')
    expected={'config':config(),'planned_cells':cases(config()),'sources':suite.source_identity(ROOT)}
    if m['identity']!=expected or m['identity_sha256']!=digest(expected):raise ValueError('native plan drift')
    for p,h in m['inputs'].items():
        if sha(out/p)!=h:raise ValueError('source acquisition input drift')
    inventory=read(out/'seed-reservation-check.json')
    if inventory['seeds']!=list(SEEDS) or inventory['collisions']:raise ValueError('source reservation differs')
    for p,h in inventory['checked_manifests'].items():
        if sha(ROOT/p)!=h:raise ValueError('source reservation evidence drift')
    for p,h in m['external_inputs'].items():
        if sha(ROOT/p)!=h:raise ValueError('external source evidence drift')
    if (m['native_source_attempts'],m['valid_reply_ceiling'],m['recovery_evaluations'])!=(6,240,0):
        raise ValueError('source allocation drift')
    return m


def run(out):
    m=verify(out);published(out,'manifest.json');published(PROOF.parent,PROOF.name)
    cfg=m['identity']['config'];environment=dict(os.environ)
    environment[cfg['api_key_env']]=Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    receipts={}
    with suite.suite_lock(out):
        for c in m['identity']['planned_cells']:
            directory=out/c['cell_id']
            if directory.exists():raise ValueError('source attempt exists; no automatic replay or replacement')
            if suite.source_identity(ROOT)!=m['identity']['sources']:raise ValueError('native source drift')
            command=suite.episode_command(ROOT,out,cfg,c)
            write_new(directory/'process.json',{'schema':SCHEMA,'cell_id':c['cell_id'],
                'manifest_sha256':m['identity_sha256'],'outer_manifest_sha256':m['sha256'],
                'command':command,'outer_timeout_s':c['outer_timeout_s'],'runner_pid':os.getpid()})
            execution=run_process(command,cwd=ROOT,log_path=directory/'process.log',
                                  timeout_s=c['outer_timeout_s'],env=environment)
            write_new(directory/'execution.json',{**execution,'schema':SCHEMA,'cell_id':c['cell_id'],
                'manifest_sha256':m['identity_sha256'],'outer_manifest_sha256':m['sha256']})
            receipts[c['cell_id']]=sha(directory/'execution.json')
            row=audit_episode(out,c,m)
            print(json.dumps({'cell':c['cell_id'],'valid':row['valid'],'success':row['success'],'status':row['status']}),flush=True)
        write_new(out/'results.json',{'status':'finished','manifest_sha256':m['sha256'],'executions':receipts})


def observed_cost(directory):
    path=directory/'runtime/responses.jsonl';records=[]
    if path.exists():
        records=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    known=[];unknown=0
    for row in records:
        value=row.get('usage')
        if (isinstance(value,dict) and all(type(value.get(k)) is int and value[k]>=0
                                          for k in ('prompt_tokens','completion_tokens'))):
            measured=usage(row)
            if all(type(v) is int and v>=0 for v in measured.values()):known.append(measured)
            else:unknown+=1
        else:unknown+=1
    result_path=directory/'result.json';r=read(result_path) if result_path.exists() else {}
    steps=r.get('accounting',{}).get('env_steps')
    if type(steps) is not int or steps<0:steps=None
    return {'journal_present':path.exists(),'journaled_http_attempts':len(records),
        'valid_model_replies':sum(bool(x.get('valid_reply')) for x in records),
        'known_tokens':{key:sum(v[key] for v in known) for key in TOKENS},
        'attempts_without_usage':unknown,'physical_steps':steps,
        'wall_s':read(directory/'execution.json')['wall_s']}


def audit(out,destination):
    m=verify(out);terminal=read(out/'results.json');plan=m['identity']['planned_cells']
    if terminal['status']!='finished' or terminal['manifest_sha256']!=m['sha256']:
        raise ValueError('source terminal differs')
    ids={c['cell_id'] for c in plan}
    if set(terminal['executions'])!=ids:raise ValueError('source denominator changed')
    folders={p.parent.name for p in out.rglob('execution.json')}
    if folders!=ids:raise ValueError('unaccounted source attempt')
    rows=[];raw={}
    for c in plan:
        directory=out/c['cell_id'];execution=read(directory/'execution.json');process=read(directory/'process.json')
        if sha(directory/'execution.json')!=terminal['executions'][c['cell_id']]:raise ValueError('source receipt drift')
        if (execution['schema']!=SCHEMA or execution['outer_manifest_sha256']!=m['sha256']
                or execution['manifest_sha256']!=m['identity_sha256'] or execution['cell_id']!=c['cell_id']
                or process['outer_manifest_sha256']!=m['sha256'] or process['manifest_sha256']!=m['identity_sha256']
                or process['cell_id']!=c['cell_id'] or process['outer_timeout_s']!=c['outer_timeout_s']
                or process['command']!=suite.episode_command(ROOT,out,m['identity']['config'],c)):
            raise ValueError('native source execution differs from plan')
        row=audit_episode(out,c,m);row['observed_cost']=observed_cost(directory);rows.append(row)
        for path in directory.rglob('*'):
            if path.is_file():raw[path.relative_to(out).as_posix()]=sha(path)
    report=seal({'schema':'native-recovery-source-audit-v1','audit_valid':True,'complete_accounting':True,
        'manifest_sha256':m['sha256'],'terminal_sha256':sha(out/'results.json'),'auditor_sha256':sha(__file__),
        'all_native_valid':all(r['valid'] for r in rows),'native_source_attempts':len(rows),
        'valid_sources':sum(r['valid'] for r in rows),'source_successes':sum(bool(r['valid'] and r['success']) for r in rows),
        'journaled_http_attempts':sum(r['observed_cost']['journaled_http_attempts'] for r in rows),
        'known_tokens':{k:sum(r['observed_cost']['known_tokens'][k] for r in rows) for k in TOKENS},
        'attempts_without_usage':sum(r['observed_cost']['attempts_without_usage'] for r in rows),
        'missing_journals':sum(not r['observed_cost']['journal_present'] for r in rows),
        'known_physical_steps':sum(r['observed_cost']['physical_steps'] or 0 for r in rows),
        'unknown_step_attempts':sum(r['observed_cost']['physical_steps'] is None for r in rows),
        'episodes':rows,'raw_inputs':raw,'recovery_evaluations':0,'scope':m['scope']})
    write_new(destination,report)
    print(json.dumps({k:report[k] for k in ('complete_accounting','all_native_valid','native_source_attempts','valid_sources','source_successes','journaled_http_attempts','known_tokens')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group();g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):raise ValueError('repository run required')
    if args.audit:
        dest=args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'):raise ValueError('repository audit required')
        audit(out,dest)
    elif args.run:run(out)
    else:prepare(out)


if __name__=='__main__':main()
