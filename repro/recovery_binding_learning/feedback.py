"""Audited single-binding-site continuation labels, with identity-free inputs."""
from repro.program_learning.artifacts import ROOT,read,sha,digest,verify_seal
from repro.recovery_joint_state.compact import logged
from repro.recovery_rebinding.compiler import plan
from scripts import run_recovery_online_binding as online
from .context import extract,features

SOURCE=ROOT/'runs/recovery-online-binding-v1-20261116'
PROOF=ROOT/'results/recovery-online-binding-v1-20261116/final-audit.json'
ARMS=('none','partial','full')


def dataset():
    m=online.verify(SOURCE);proof=verify_seal(read(PROOF));terminal=read(SOURCE/'results.json')
    if not (proof['complete_valid'] and proof['online_validation_passed']
            and proof['manifest_sha256']==m['sha256'] and proof['terminal_sha256']==sha(SOURCE/'results.json')):
        raise ValueError('complete matched online evidence required')
    matrices={}
    for arm in ARMS:
        path=SOURCE/'matrices'/f'{arm}.json'
        if sha(path)!=terminal['matrices'][arm]:raise ValueError('feedback matrix changed')
        matrices[arm]=read(path)
    inputs=[];labels=[];provenance=[];no_trigger=[]
    for case in m['cases']:
        cid=case['id'];parent=read(SOURCE/'parents'/f"{case['program']}.json")
        reference=SOURCE/'none'/cid
        events=logged(reference,'ONLINE_BINDING_SITE')
        first=next((i for i,e in enumerate(events) if e['trigger']),None)
        if first is None:
            no_trigger.append({'case':cid,'reason':'no executed binding intervention; no counterfactual edit label fabricated'})
            continue
        event=events[first];snaps=logged(reference,'MEMORY_PATCH_EVENT');snap=snaps[first]
        site=next(s for s in plan(parent['responses'])['motions'] if s['statement']==event['statement'])
        spec=extract(parent,site)
        scale=read(reference/'public_trace.json')[0]['returned']['state']['world_scale']
        value=features(spec,snap['before'],snap['fresh'],step=event['step'],horizon=parent['max_episode_steps'],scale=scale)
        index=len(inputs);inputs.append(value);branches=[];evidence={}
        for arm in ARMS:
            directory=SOURCE/arm/cid;row=matrices[arm][cid];result=read(directory/'result.json')
            if not row['valid'] or row['result']!=result or row['receipt']!=read(directory/'receipt.json'):
                raise ValueError('feedback result/receipt differs')
            for p,h in result['evidence_sha256'].items():
                if sha(directory/p)!=h:raise ValueError('feedback raw evidence changed')
            ev=logged(directory,'ONLINE_BINDING_SITE')[first];patch=logged(directory,'MEMORY_PATCH_EVENT')[first]
            if (any(ev[k]!=event[k] for k in ('statement','step','used_before','trigger'))
                    or patch['before']!=snap['before'] or patch['fresh']!=snap['fresh']
                    or read(directory/'actions.json')[:event['step']]!=read(reference/'actions.json')[:event['step']]):
                raise ValueError('feedback reached states do not match')
            operations=['refresh' if n in patch['selected_roots'] else 'keep' for n in spec['private_roots']]
            branches.append({'operations':operations,'task_success':result['success'],
                'total_physical_steps':result['env_steps'],'total_state_queries':result['public_state_queries']})
            evidence[arm]={'result_sha256':sha(directory/'result.json'),'receipt_sha256':sha(directory/'receipt.json')}
        labels.append({'example_index':index,'branches':branches})
        provenance.append({'example_index':index,'case':cid,'source_program_sha256':parent['sha256'],
            'source_statement':site['statement'],'event_index':first,'context_spec':spec,
            'input_sha256':digest(value),'branches':evidence})
    if len(inputs)!=10 or len(no_trigger)!=2:raise ValueError('frozen feedback cohort differs')
    return {'schema':'binding-continuation-feedback-v1','inputs':inputs,'paired_outcomes':labels,
        'provenance':provenance,'no_trigger_cases':no_trigger,
        'audit_sha256':sha(PROOF),'manifest_sha256':m['sha256'],'terminal_sha256':sha(SOURCE/'results.json'),
        'scope':'Ten first-eligible states on three exposed programs. Each branch changes this site only; '
                'later binding updates are disabled and simple physical recovery continues. '
                'Two no-trigger cases supply no fabricated edit outcomes. No new native cost.'}


def model_payload(data,matched):
    return {'binding_inputs':data['inputs'],
        'paired_continuation_outcomes':data['paired_outcomes'] if matched else [],
        'label_contract':'Branches share the reached state and differ only in the listed binding operations. '
            'Later binding updates are off; the original source and simple physical recovery continue. '
            'Costs cover the entire episode, including its shared prefix. These are exposed development inputs.',
        'evaluation_contract':'Propose general policies for new source code. Complete native episodes will '
            'evaluate waiting for later sites and operations without observed labels. No transfer outcome is supplied.'}
