"""API-cap correction with immutable v1 accounting and strict runtime audit."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_native_sources.registry import registered
from repro.recovery_grasp_repair.compiler import application
from repro.recovery_grasp_repair_v2.baseline import BODY, MONITOR
from scripts import run_grasp_repair_pilot as pilot
from scripts import audit_grasp_repair_runtime as strict

PROTOCOL = ROOT/'docs/recovery-grasp-repair-pilot-v2.md'
V1 = ROOT/'runs/recovery-grasp-repair-pilot-v1-20261116'
V1_PROOF = ROOT/'results/recovery-grasp-repair-pilot-v1-20261116/native-audit.json'
V1_RUNTIME = ROOT/'results/recovery-grasp-repair-pilot-v1-20261116/runtime-audit.json'
BASE_IMPLEMENTATION = pilot.implementation


def implementation():
    return {'pilot': BASE_IMPLEMENTATION(), 'revision': sha(__file__), 'strict_runtime': sha(strict.__file__),
            'revised_body': sha(ROOT/'repro/recovery_grasp_repair_v2/baseline.py')}


def prerequisite():
    prior = pilot.prerequisite()
    proof = verify_seal(read(V1_PROOF)); runtime = verify_seal(read(V1_RUNTIME))
    if (not proof['complete_accounting'] or runtime['primary_audit_sha256'] != sha(V1_PROOF)
            or runtime != strict.audit(V1, V1_PROOF)):
        raise ValueError('complete v1 evidence and strict error accounting required')
    return prior


def prepare(out):
    prior = prerequisite(); apps = {}; ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    with registered(pilot.replay.MAPPING):
        for arm, source_arm in pilot.ARMS.items():
            for pid in sorted({c['program'] for c in prior['cases']}):
                parent = read(pilot.controls.SOURCE/'parents'/f'{pid}.json')
                base = read(pilot.SOURCE/'prepared'/source_arm/f'{pid}.json')
                apps[(arm, pid)] = application(parent, base, ref, body=BODY, monitor=MONITOR)
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, pilot.PROOF, pilot.SOURCE/'manifest.json', pilot.SOURCE/'results.json', V1_PROOF, V1_RUNTIME]
    write_new(out/'manifest.json', seal({'schema': 'multistep-regrasp-control-pilot-v2',
        'implementation': implementation(), 'cases': prior['cases'], 'arms': list(pilot.ARMS), 'ref': ref,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 12, 'model_call': 0}, 'budget_owner': 'multistep_regrasp_control_v2',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'API-valid speed revision of fixed hand-written regrasp; v1 rejection costs retained; not learned recovery synthesis.'}))


def context():
    stack = ExitStack()
    for name, value in (('implementation', implementation), ('BODY', BODY), ('MONITOR', MONITOR)):
        stack.enter_context(patch.object(pilot, name, value))
    return stack


def run(out):
    prerequisite()
    with context(): pilot.run(out)


def audit(out, dest):
    dest = dest.resolve()
    prerequisite()
    with context(): pilot.audit(out, dest.parent/'base-audit.json')
    native = dest.parent/'native-audit.json'; base = verify_seal(read(dest.parent/'base-audit.json'))
    runtime = strict.audit(out, native); runtime_path = dest.parent/'runtime-audit.json'; write_new(runtime_path, runtime)
    report = seal({'schema': 'multistep-regrasp-control-pilot-v2-audit',
        'manifest_sha256': base['manifest_sha256'], 'auditor_sha256': sha(__file__),
        'base_audit_sha256': sha(dest.parent/'base-audit.json'), 'runtime_audit_sha256': sha(runtime_path),
        'complete_accounting': base['complete_accounting'],
        'comparison_valid': base['comparison_valid'] and runtime['valid_program_execution'],
        'valid_program_execution': runtime['valid_program_execution'],
        **{k: base[k] for k in ('summaries', 'costs', 'comparisons', 'physical_recovery', 'scope')},
        'inherited_invalid_v1_attempts': len(read(V1_RUNTIME)['invalid_program_cases']),
        'learned_method_admitted': False})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'summaries', 'comparisons', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())


if __name__ == '__main__': main()
