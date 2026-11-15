"""Freeze/run/audit the compact-log revision without changing frozen v1 files."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import read,sha,seal,verify_seal,write_new
from repro.recovery_joint_state import study,compact
from scripts import run_recovery_joint_state as original
from scripts import report_recovery_joint_state as reporter
from scripts import run_recovery_memory_preflight as memory
from scripts.run_recovery_fixed_pool import published

PROTOCOL=ROOT/'docs/recovery-joint-state-diagnostic-v2.md'
PRIOR=ROOT/'results/recovery-joint-state-diagnostic-v1-20261116/interruption-audit.json'
ORIGINAL_IMPLEMENTATION=original.implementation


def implementation():
    paths=[Path(__file__),ROOT/'repro/recovery_joint_state/compact.py',
           ROOT/'scripts/report_recovery_joint_state_interruption.py']
    return {'frozen_v1':ORIGINAL_IMPLEMENTATION(),
            'compact_revision':{p.relative_to(ROOT).as_posix():sha(p) for p in paths},
            'prior_interruption_audit_sha256':sha(PRIOR)}


def validate_prior(check_publication=False):
    proof=verify_seal(read(PRIOR))
    if (not proof['complete_native_references_valid'] or not proof['reference_parity_passed']
            or proof['experiment_complete'] or proof['factorial_interventions_executed']!=0
            or proof['costs']['native_attempts']!=24
            or proof['auditor_sha256']!=sha(ROOT/'scripts/report_recovery_joint_state_interruption.py')):
        raise ValueError('prior interruption disposition differs')
    for path,h in proof['snapshot'].items():
        if sha(ROOT/path)!=h:raise ValueError('prior attempt evidence changed')
    if check_publication:published(PRIOR.parent,PRIOR.name)
    return proof


@contextmanager
def revision():
    with (patch.object(original,'implementation',implementation),
          patch.object(study,'application',compact.application),
          patch.object(study,'logged',compact.logged)):
        yield


def prepare(out):
    validate_prior()
    source=original.SOURCE
    prior=memory.verify(source)
    proof=verify_seal(read(original.PROOF))
    if not (proof['preflight_passed'] and proof['manifest_sha256']==prior['sha256']
            and proof['terminal_sha256']==sha(source/'results.json')
            and proof['auditor_sha256']==sha(ROOT/'scripts/run_recovery_memory_preflight.py')):
        raise ValueError('native binding preflight required')
    published(original.PROOF.parent,original.PROOF.name)
    controls=ROOT/'runs/recovery-rebinding-controls-v1-20261116'
    cases=read(controls/'manifest.json')['cases']
    if len(cases)!=12 or {c['seed'] for c in cases}!={1802,1803}:raise ValueError('unchanged exposed cases required')
    parents={i:read(source/'parents'/f'{i}.json') for i in range(3)}
    base=read(source/'base.json')
    ref={'path':PROTOCOL.relative_to(ROOT).as_posix(),'sha256':sha(PROTOCOL)}
    apps={arm:{i:study.reference_app(p,base,ref,arm) for i,p in parents.items()} for arm in ('plain','references')}
    out.mkdir(parents=True,exist_ok=False)
    write_new(out/'base.json',base)
    for i,p in parents.items():write_new(out/'parents'/f'{i}.json',p)
    for arm,group in apps.items():
        for i,app in group.items():write_new(out/'prepared'/arm/f'{i}.json',app)
    inputs={p.relative_to(out).as_posix():sha(p) for p in out.rglob('*') if p.is_file()}
    external=[original.PROOF,PROTOCOL,PRIOR,source/'manifest.json',source/'results.json',
              controls/'manifest.json',ROOT/'docs/recovery-joint-state-diagnostic-v1.md']
    write_new(out/'manifest.json',seal({'schema':'joint-state-diagnostic-v2','implementation':implementation(),
        'inputs':inputs,'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in external},
        'cases':cases,'arms':list(study.ARMS),'ref':ref,'threshold_m':.001,
        'limits':{'rollout':96,'model_call':0},'budget_owner':'joint_state_diagnostic_v2',
        'watchdog_s':180,'model_timeout_s':75,
        'scope':'Same exposed six-arm diagnostic with compact joined logs. Prior stopped 24 attempts are additional; no learned method or transfer claim.'}))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    modes=p.add_mutually_exclusive_group();modes.add_argument('--run',action='store_true');modes.add_argument('--audit',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):raise ValueError('repository run required')
    with revision():
        if args.run:
            validate_prior(True);original.run(out)
        elif args.audit:
            destination=args.audit.resolve()
            if not destination.is_relative_to(ROOT/'results'):raise ValueError('repository report required')
            prior=validate_prior(True);report=reporter.audit(out)
            report.pop('sha256')
            report['schema']='joint-state-diagnostic-audit-v2'
            report['base_auditor_sha256']=report['auditor_sha256'];report['auditor_sha256']=sha(__file__)
            report['prior_interruption']={'path':PRIOR.relative_to(ROOT).as_posix(),'sha256':sha(PRIOR),'costs':prior['costs']}
            report['costs_including_stopped_v1']={k:report['costs'][k]+prior['costs'][k]
                                                for k in ('native_attempts','physical_steps','public_queries','model_calls')}
            write_new(destination,seal(report))
            print(json.dumps({k:report[k] for k in ('complete_valid','mechanism_comparison_valid','scheduled_cases','available_probe_cases','summaries','costs_including_stopped_v1')}))
        else:prepare(out)


if __name__=='__main__':main()
