"""Evaluate a fixed multi-step regrasp body with and without xy binding updates."""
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
from repro.recovery_grasp_repair.baseline import BODY, MONITOR
from repro.recovery_joint_state.compact import logged
from scripts import run_gripper_fault_controls as controls
from scripts import run_fresh_source_replay as replay

SOURCE = ROOT/'runs/recovery-gripper-fault-controls-v1-20261116'
PROOF = ROOT/'results/recovery-gripper-fault-controls-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-grasp-repair-pilot-v1.md'
ARMS = {'regrasp': 'none', 'regrasp_xy': 'xy'}
CONTROL_IMPLEMENTATION = controls.implementation


def implementation():
    return {'controls': CONTROL_IMPLEMENTATION(), 'pilot': sha(__file__),
            'repair': {p.relative_to(ROOT).as_posix(): sha(p)
                       for p in sorted((ROOT/'repro/recovery_grasp_repair').glob('*.py'))}}


def prerequisite():
    m = verify_seal(read(SOURCE/'manifest.json')); proof = verify_seal(read(PROOF))
    if (m['implementation'] != CONTROL_IMPLEMENTATION() or not proof['comparison_valid']
            or not proof['complete_accounting'] or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(controls.__file__)):
        raise ValueError('complete qualified fixed-control evidence required')
    for p, h in proof['raw_inputs'].items():
        if sha(SOURCE/p) != h: raise ValueError('prior fixed-control evidence drift')
    return m


def prepare(out):
    prior = prerequisite(); apps = {}; ref = {'path': PROTOCOL.relative_to(ROOT).as_posix(), 'sha256': sha(PROTOCOL)}
    with registered(replay.MAPPING):
        for arm, source_arm in ARMS.items():
            for pid in sorted({c['program'] for c in prior['cases']}):
                parent = read(controls.SOURCE/'parents'/f'{pid}.json')
                base = read(SOURCE/'prepared'/source_arm/f'{pid}.json')
                apps[(arm, pid)] = application(parent, base, ref, body=BODY, monitor=MONITOR)
    out.mkdir(parents=True, exist_ok=False)
    for (arm, pid), app in apps.items(): write_new(out/'prepared'/arm/f'{pid}.json', app)
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json']
    write_new(out/'manifest.json', seal({'schema': 'multistep-regrasp-control-pilot-v1',
        'implementation': implementation(), 'cases': prior['cases'], 'arms': list(ARMS), 'ref': ref,
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'limits': {'rollout': 12, 'model_call': 0}, 'budget_owner': 'multistep_regrasp_control_v1',
        'watchdog_s': 240, 'model_timeout_s': 75,
        'scope': 'Fixed hand-written multi-step regrasp, with/without xy updates; not learned recovery synthesis.'}))


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['limits'] != {'rollout': 12, 'model_call': 0}
            or m['arms'] != list(ARMS) or m['cases'] != read(SOURCE/'manifest.json')['cases']):
        raise ValueError('implementation, schedule or budget drift')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in paths.items():
            if sha(root/p) != h: raise ValueError('frozen input drift')
    if reconstruct:
        with registered(replay.MAPPING):
            for arm, source_arm in ARMS.items():
                for pid in sorted({c['program'] for c in m['cases']}):
                    base = read(SOURCE/'prepared'/source_arm/f'{pid}.json')
                    app = application(read(controls.SOURCE/'parents'/f'{pid}.json'), base, m['ref'], body=BODY, monitor=MONITOR)
                    if app != read(out/'prepared'/arm/f'{pid}.json'): raise ValueError('compiled repair differs')
    return m


def context():
    stack = ExitStack()
    for name, value in (('verify', verify), ('implementation', implementation), ('ARMS', tuple(ARMS))):
        stack.enter_context(patch.object(controls, name, value))
    return stack


def run(out):
    prerequisite()
    with context(): controls.run(out)


def audit(out, dest):
    m = verify(out, reconstruct=True); prerequisite()
    native_proof = dest.parent/'native-audit.json'
    with context(): controls.audit(out, native_proof)
    proof = verify_seal(read(native_proof)); comparisons = {}; physical = []
    for arm, source_arm in ARMS.items():
        old = read(SOURCE/'matrices'/f'{source_arm}.json')
        new = read(out/'matrices'/f'{arm}.json')
        gains, regressions, common = [], [], []
        for c in m['cases']:
            cid = c['id']; a = old[cid]['result']; b = new[cid]['result']; valid = old[cid]['valid'] and new[cid]['valid']
            if valid and b['success'] and not a['success']: gains.append(cid)
            if valid and a['success'] and not b['success']: regressions.append(cid)
            if valid and a['success'] and b['success']: common.append(cid)
            events = logged(out/arm/cid, 'MONITOR_EVENT') if new[cid]['valid'] else []
            repairs = [e for e in events if e['repaired']]
            if len(repairs) > 2 or any(not 0 <= e['repair_steps'] <= 14 for e in repairs):
                raise ValueError('physical repair invocation/step cap violated')
            physical.append({'arm': arm, 'case': cid, 'repairs': repairs,
                             'total_repair_steps': sum(e['repair_steps'] for e in repairs)})
        comparisons[arm] = {'baseline': source_arm, 'gains': gains, 'regressions': regressions,
            'paired_success_cases': common,
            'paired_success_costs': {label: {'steps': sum(rows[c]['result']['env_steps'] for c in common),
                'queries': sum(rows[c]['result']['public_state_queries'] for c in common)}
                for label, rows in (('baseline', old), ('regrasp', new))}}
    report = seal({'schema': 'multistep-regrasp-control-pilot-audit-v1',
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'native_audit': native_proof.relative_to(ROOT).as_posix(), 'native_audit_sha256': sha(native_proof),
        'complete_accounting': proof['complete_accounting'], 'comparison_valid': proof['comparison_valid'],
        'summaries': proof['summaries'], 'costs': proof['costs'], 'comparisons': comparisons,
        'physical_recovery': physical, 'learned_method_admitted': False, 'scope': m['scope']})
    write_new(dest, report)
    print(json.dumps({k: report[k] for k in ('comparison_valid', 'summaries', 'comparisons', 'costs')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    args = p.parse_args(); out = args.out.resolve()
    if args.prepare: prepare(out)
    elif args.run: run(out)
    else: audit(out, args.audit)


if __name__ == '__main__': main()
