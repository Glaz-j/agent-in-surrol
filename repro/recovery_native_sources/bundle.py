"""A new source schema; old ten-task native bundle validators stay unchanged."""
from pathlib import Path

from repro.program_learning.artifacts import ROOT,read,sha,digest,verify_seal
from scripts import acquire_recovery_source_programs as collector
from scripts.report_paired_suite import audit_episode

SCHEMA='recovery-native-development-source-bundle-v1'


def repository_path(value):
    if not isinstance(value,str) or Path(value).is_absolute():raise ValueError('relative source evidence path required')
    path=(ROOT/value).resolve()
    if not path.is_relative_to(ROOT):raise ValueError('foreign source evidence')
    return path


def source_evidence(source,proof):
    m=collector.verify(source);a=verify_seal(read(proof));terminal=read(source/'results.json')
    if not (a['audit_valid'] and a['complete_accounting'] and a['native_source_attempts']==6
            and a['manifest_sha256']==m['sha256'] and a['terminal_sha256']==sha(source/'results.json')
            and a['auditor_sha256']==sha(ROOT/'scripts/acquire_recovery_source_programs.py')
            and terminal['status']=='finished' and terminal['manifest_sha256']==m['sha256']):
        raise ValueError('complete audited source acquisition required')
    if {r['cell_id'] for r in a['episodes']}!={c['cell_id'] for c in m['identity']['planned_cells']}:
        raise ValueError('source audit denominator differs')
    for p,h in a['raw_inputs'].items():
        path=(source/p).resolve()
        if not path.is_relative_to(source) or sha(path)!=h:raise ValueError('audited source evidence changed')
    return m,a


def extract(source,proof,seed,source_id):
    source=Path(source).resolve();proof=Path(proof).resolve()
    if not source.is_relative_to(ROOT/'runs') or not proof.is_relative_to(ROOT/'results'):
        raise ValueError('repository source evidence required')
    if type(source_id) is not int or source_id<100:raise ValueError('new source namespace required')
    m,a=source_evidence(source,proof)
    planned=[c for c in m['identity']['planned_cells'] if c['seed']==seed]
    if len(planned)!=3 or {c['task'] for c in planned}!=set(collector.TASKS):
        raise ValueError('complete three-task source batch required')
    rows={r['cell_id']:r for r in a['episodes']};policies={};unavailable={}
    for c in planned:
        row=rows[c['cell_id']];directory=source/c['cell_id']
        replay=audit_episode(source,c,m)
        if replay!={k:v for k,v in row.items() if k!='observed_cost'}:
            raise ValueError('native source audit does not reconstruct')
        if not row['valid']:
            unavailable[c['task']]={'cell_id':c['cell_id'],'status':row['status'],'errors':row['errors']}
            continue
        result=read(directory/'result.json');messages=read(directory/'runtime/messages.json')
        responses=[message for message in messages if message.get('role')=='assistant']
        cfg=m['identity']['config']
        policies[c['task']]={'task':c['task'],'source_cell_id':c['cell_id'],'source_seed':seed,
            'source_status':row['status'],'source_environment_success':row['success'],
            'source_evidence_sha256':row['evidence_sha256'],
            'source_message_sha256':[digest(message) for message in messages],
            'source_code_sha256':{p.name:sha(p) for p in sorted((directory/'workspace').glob('cell_*.py'))},
            'source_development_cost':{'tokens':row['tokens'],'counts':row['counts'],'cost_usd':None},
            'execution':{'feedback':cfg['feedback'],'images':cfg['images'],'tool_choice':cfg['tool_choice'],
                'nudges':cfg['nudges'],'model_reply_budget':cfg['model_reply_budget'],
                'max_episode_steps':result['max_episode_steps'],'online_budget_s':c['budget_s']},
            'responses':responses,'response_sequence_sha256':digest(responses)}
    value={'schema':SCHEMA,'source_id':source_id,'generation_seed':seed,
        'source_run':source.relative_to(ROOT).as_posix(),'source_audit':proof.relative_to(ROOT).as_posix(),
        'source_manifest_sha256':m['sha256'],'source_audit_file_sha256':sha(proof),
        'source_terminal_sha256':sha(source/'results.json'),'collector_implementation':m['implementation'],
        'planned_cells':[c['cell_id'] for c in planned],'policies':policies,'unavailable':unavailable,
        'selection_rule':'All three planned tasks from one source-generation seed, regardless of task success; invalid source attempts retained as unavailable. No replacements.',
        'scope':'Newly generated development source programs; no recovery benefit or final transfer claim.'}
    return {**value,'bundle_sha256':digest(value)}


def verify(bundle):
    if bundle.get('schema')!=SCHEMA or bundle.get('bundle_sha256')!=digest({k:v for k,v in bundle.items() if k!='bundle_sha256'}):
        raise ValueError('new native source bundle identity mismatch')
    expected=extract(repository_path(bundle['source_run']),repository_path(bundle['source_audit']),
                     bundle['generation_seed'],bundle['source_id'])
    if bundle!=expected:raise ValueError('new native source lineage or response sequence differs')
    return bundle
