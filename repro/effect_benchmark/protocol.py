"""Full coverage requested after the small-sample gate; no algorithm retuning."""
import hashlib
from pathlib import Path
from repro.effect_recovery.suite import implementation as pilot_identity, configuration as pilot_configuration
from repro.confirmation.program import ECM_TASKS
from repro.deployment.suite import SOURCES
from repro.paired.suite import TASKS
from repro.offline.bundle import read
from repro.offline.identity import digest

ROOT=Path(__file__).resolve().parents[2]
STAGE='effect_normal_benchmark'
POLICIES=('contact_slow','effect','effect_fast')
BASELINE='results/normal-extension-v1-20261112/balanced-normal-final.json'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def configuration(task,policy):
    if task not in TASKS or policy not in POLICIES:
        raise ValueError('undeclared task/policy')
    c=pilot_configuration(task,policy)
    if task in ECM_TASKS:
        # ECM has no gripper or grasp state. Its exact native code is unchanged.
        return {**c,'effect_mode':None,'effect_applicability':'unchanged_ecm'}
    return {**c,'effect_applicability':'closed_single_move_speed_cap' if policy=='contact_slow' else
            'no_bimanual_regrasp' if task in ('NeedleRegrasp','BiPegTransfer') else 'single_arm_effect_check'}


def cases(stage=STAGE):
    if stage!=STAGE:raise ValueError('benchmark stage required')
    bundles={s:read(ROOT/p) for s,p in SOURCES.items()}
    return [{'id':f'{t}_r{s}_s{k}_clean_{a}','task':t,'source':s,'seed':k,
             'condition':'clean','policy':a,'analysis_group':'normal',
             'bundle_path':SOURCES[s],'bundle_sha256':bundles[s]['bundle_sha256'],
             'configuration':configuration(t,a)}
            for s in (0,1,2) for k in range(1000,1010) for t in TASKS for a in POLICIES]


def implementation():
    return {'pilot':pilot_identity(),'benchmark_sources':{
         p.relative_to(ROOT).as_posix():sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
         'runner_sha256':sha(ROOT/'scripts/run_effect_benchmark.py')}


def validate_manifest(path):
    m=read(path)
    if m.get('schema')!='effect-benchmark-manifest-v1' or m.get('stage')!=STAGE:
        raise ValueError('benchmark manifest schema')
    if m['sha256']!=digest({k:v for k,v in m.items() if k!='sha256'}):
        raise ValueError('benchmark manifest digest')
    if m['implementation']!=implementation() or m['cases']!=cases() or len(m['cases'])!=900:
        raise ValueError('benchmark implementation/selection drift')
    for e in m['evidence']:
        if sha(ROOT/e['path'])!=e['sha256']:raise ValueError('benchmark input changed: '+e['path'])
    return m
