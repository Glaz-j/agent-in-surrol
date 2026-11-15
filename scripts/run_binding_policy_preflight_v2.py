"""Six-case correction of the inline-observation comparator; retain v1 costs."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,digest,seal,verify_seal,write_new
from repro.recovery_binding_learning.compiler import application
from repro.recovery_binding_learning.baseline_revision import FIXED,PARTIAL
from repro.recovery_binding_learning.feedback import dataset
from repro.recovery_binding_learning.proposal import evaluate
from repro.recovery_joint_state.study import direct_positions
from repro.recovery_rebinding.compiler import plan
from repro.recovery_joint_state.compact import logged
from scripts import run_binding_policy_preflight as original
from scripts.run_recovery_fixed_pool import published

SOURCE=ROOT/'runs/recovery-binding-policy-preflight-v1-20261116'
PROOF=ROOT/'results/recovery-binding-policy-preflight-v1-20261116/final-audit.json'
PROTOCOL=ROOT/'docs/recovery-binding-policy-baseline-revision-v2.md'


def check_training_masks():
    data=dataset()
    for inputs,label in zip(data['inputs'],data['paired_outcomes']):
        if evaluate(PARTIAL,inputs)!=label['branches'][1]['operations']:
            raise ValueError('corrected comparator differs from original control edits')
    return {'paired_states':len(data['inputs']),'all_original_operations_match':True,'feedback_sha256':digest(data)}


def prepare(out):
    previous=original.verify(SOURCE);proof=verify_seal(read(PROOF))
    if not (proof['complete_valid'] and proof['preflight_passed']
            and proof['manifest_sha256']==previous['sha256'] and proof['terminal_sha256']==sha(SOURCE/'results.json')
            and proof['auditor_sha256']==sha(ROOT/'scripts/run_binding_policy_preflight.py')):
        raise ValueError('complete retained v1 interface audit required')
    checks=check_training_masks();base=read(SOURCE/'base.json')
    parents={i:read(SOURCE/'parents'/f'{i}.json') for i in range(3)}
    ref={'path':PROTOCOL.relative_to(ROOT).as_posix(),'sha256':sha(PROTOCOL)}
    apps={i:application(parent,base,ref,PARTIAL) for i,parent in parents.items()}
    out.mkdir(parents=True,exist_ok=False)
    write_new(out/'base.json',base);write_new(out/'training-mask-check.json',checks)
    for i,parent in parents.items():
        write_new(out/'parents'/f'{i}.json',parent);write_new(out/'prepared/partial'/f'{i}.json',apps[i])
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}
    external=[PROOF,PROTOCOL,SOURCE/'manifest.json',SOURCE/'results.json',original.PROOF]
    write_new(out/'manifest.json',seal({'schema':'binding-policy-native-preflight-v2','implementation':implementation(),
        'inputs':inputs,'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'cases':previous['cases'],'arms':['partial'],'ref':ref,'limits':{'rollout':6,'model_call':0},
        'budget_owner':'binding_policy_preflight_v2','watchdog_s':180,'model_timeout_s':75,
        'scope':'Corrected inline-observation baseline and native interface; prior 18 attempts retained, no learned benefit claim.'}))


def verify(out,reconstruct=False):
    m=verify_seal(read(out/'manifest.json'))
    if m['implementation']!=implementation() or m['arms']!=['partial'] or m['limits']!={'rollout':6,'model_call':0}:
        raise ValueError('revision allocation or implementation drift')
    for root,files in ((out,m['inputs']),(ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p)!=h:raise ValueError('revision input drift')
    if reconstruct:
        if check_training_masks()!=read(out/'training-mask-check.json'):raise ValueError('training operation check differs')
        for i in range(3):
            app=application(read(out/'parents'/f'{i}.json'),read(out/'base.json'),m['ref'],PARTIAL)
            if digest(app)!=digest(read(out/'prepared/partial'/f'{i}.json')):raise ValueError('revised source differs')
    return m


def revision():
    from contextlib import ExitStack
    stack=ExitStack()
    stack.enter_context(patch.object(original,'implementation',implementation))
    stack.enter_context(patch.object(original,'verify',verify))
    stack.enter_context(patch.object(original,'FIXED',FIXED))
    return stack


# Capture the immutable implementation function before entering a scoped patch.
ORIGINAL_IMPLEMENTATION=original.implementation
def implementation():
    files=[Path(__file__),ROOT/'repro/recovery_binding_learning/baseline_revision.py',
           ROOT/'repro/recovery_binding_learning/feedback.py']
    return {'frozen_v1':ORIGINAL_IMPLEMENTATION(),
            'baseline_revision':{p.relative_to(ROOT).as_posix():sha(p) for p in files}}


def audit(out,destination):
    retained=verify_seal(read(PROOF));holder=[]
    with revision(),patch.object(original,'write_new',lambda path,value:holder.append(value)),redirect_stdout(io.StringIO()):
        original.audit(out,destination)
    if len(holder)!=1:raise ValueError('unexpected base report writes')
    report=holder[0];report.pop('sha256')
    masks=[]
    for c in read(out/'manifest.json')['cases']:
        parent=read(out/'parents'/f"{c['program']}.json")
        sites={m['statement']:m for m in plan(parent['responses'])['motions']}
        snapshots=logged(out/'partial'/c['id'],'MEMORY_PATCH_EVENT')
        for event in snapshots:
            if event['selected_roots']:
                expected=direct_positions(parent,sites[event['statement']])
                if event['selected_roots']!=expected:raise ValueError('actual source-root mask differs from original rule')
                masks.append({'case':c['id'],'statement':event['statement'],'exact_original_mask':True})
    report.update(schema='binding-policy-preflight-audit-v2',base_auditor_sha256=report['auditor_sha256'],
        auditor_sha256=sha(__file__),exact_original_masks=masks,
        training_mask_check=read(out/'training-mask-check.json'),
        retained_v1={'path':PROOF.relative_to(ROOT).as_posix(),'sha256':sha(PROOF),'costs':retained['costs']},
        costs_including_v1={k:report['costs'][k]+retained['costs'][k] for k in
            ('native_attempts','physical_steps','public_queries','model_calls','invalid_executions')})
    write_new(destination,seal(report))
    print(json.dumps({k:report[k] for k in ('complete_valid','preflight_passed','summaries','costs_including_v1')}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    g=p.add_mutually_exclusive_group();g.add_argument('--run',action='store_true');g.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):raise ValueError('repository run required')
    if args.audit:
        destination=args.audit.resolve()
        if not destination.is_relative_to(ROOT/'results'):raise ValueError('repository report required')
        audit(out,destination)
    elif args.run:
        published(PROOF.parent,PROOF.name)
        with revision():original.run(out)
    else:prepare(out)


if __name__=='__main__':main()
