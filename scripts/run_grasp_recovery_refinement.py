"""Freeze and audit one bounded automatic refinement per feedback branch."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import propose, request_bytes
from repro.repair.generation import MAX_REQUEST_BYTES
from repro.paired.suite import suite_lock
from repro.recovery_native_sources.registry import registered
from repro.recovery_grasp_repair.compiler import application
from repro.recovery_grasp_repair_v2.baseline import MONITOR
from repro.recovery_grasp_refinement.feedback import dataset, payload, SOURCE, PROOF, FIXED, DEPENDENCIES
from repro.recovery_grasp_refinement.feedback import SYSTEM, TOOL, validate_population
from repro.recovery_joint import model_audit
from scripts import run_grasp_repair_pilot_v2 as pilot
from scripts import run_fresh_source_replay as replay
from scripts.run_recovery_fixed_pool import published

PROTOCOL = ROOT/'docs/recovery-grasp-refinement-v1.md'
BRANCHES = ('matched', 'unfed')
GATES = ('generated', 'fixed')


def implementation():
    files = [Path(__file__), *sorted((ROOT/'repro/recovery_grasp_synthesis').glob('*.py')),
             ROOT/'repro/program_learning/proposals.py', ROOT/'repro/recovery_joint/model_audit.py', *DEPENDENCIES, *sorted((ROOT/'repro/recovery_grasp_refinement').glob('*.py'))]
    return {'pilot': pilot.implementation(),
            'synthesis': {p.relative_to(ROOT).as_posix(): sha(p) for p in files}}


def request(data, branch):
    raw = request_bytes([{'role': 'system', 'content': SYSTEM},
        {'role': 'user', 'content': json.dumps(payload(data, branch == 'matched'), sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':'))}], TOOL)
    if len(raw) > MAX_REQUEST_BYTES: raise ValueError('synthesis context exceeds request limit')
    return raw


def prepare(out):
    data = dataset(); previous = verify_seal(read(SOURCE/'manifest.json'))
    requests = {branch: request(data, branch) for branch in BRANCHES}
    out.mkdir(parents=True, exist_ok=False); write_new(out/'feedback.json', data)
    for pid in sorted({c['program'] for c in previous['cases']}):
        write_new(out/'parents'/f'{pid}.json', read(pilot.pilot.controls.SOURCE/'parents'/f'{pid}.json'))
        write_new(out/'baselines'/f'{pid}.json', read(FIXED/'prepared/xy'/f'{pid}.json'))
    for branch in BRANCHES:
        path = out/'planned'/branch/'request.json'; path.parent.mkdir(parents=True)
        path.write_bytes(requests[branch])
    external = [PROTOCOL, PROOF, SOURCE/'manifest.json', SOURCE/'results.json',
                PROOF.parent/'base-audit.json', PROOF.parent/'native-audit.json', PROOF.parent/'runtime-audit.json', *DEPENDENCIES]
    write_new(out/'manifest.json', seal({'schema': 'grasp-recovery-refinement-v1',
        'implementation': implementation(), 'cases': previous['cases'], 'branches': list(BRANCHES), 'gates': list(GATES),
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'proposal_limits': {'rollout': 0, 'model_call': 2}, 'proposal_owner': 'grasp_recovery_refinement_v1',
        'timeout_s': 300, 'native_attempts': 0, 'planned_native_screen_cap': 48,
        'scope': 'Second development iteration: two bounded revisions, four body/predicate pairs; inherited costs remain separate and no transfer claim.'}))
    print(json.dumps({'prepared': True, 'request_bytes': {b: (out/'planned'/b/'request.json').stat().st_size for b in BRANCHES},
                      'model_calls_max': 2, 'native_attempts': 0}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['branches'] != list(BRANCHES) or m['gates'] != list(GATES)
            or m['proposal_limits'] != {'rollout': 0, 'model_call': 2}):
        raise ValueError('synthesis implementation/allocation drift')
    for root, paths in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for p, h in paths.items():
            if sha(root/p) != h: raise ValueError('frozen synthesis input drift')
    if reconstruct:
        data = dataset()
        if data != read(out/'feedback.json'): raise ValueError('feedback provenance differs')
        for b in BRANCHES:
            if request(data, b) != (out/'planned'/b/'request.json').read_bytes(): raise ValueError('planned request differs')
        for pid in sorted({c['program'] for c in m['cases']}):
            if (read(out/'parents'/f'{pid}.json') != read(pilot.pilot.controls.SOURCE/'parents'/f'{pid}.json')
                    or read(out/'baselines'/f'{pid}.json') != read(FIXED/'prepared/xy'/f'{pid}.json')):
                raise ValueError('source or scaffold substitution')
    return m


def compile_all(out, m, branch, value):
    ref_path = out/'proposals'/branch/'submission.json'
    ref = {'path': ref_path.relative_to(ROOT).as_posix(), 'sha256': sha(ref_path)}
    rows, apps = [], {}
    with registered(replay.MAPPING):
        for index, proposal in enumerate(value['programs']):
            for gate in GATES:
                for pid in sorted({c['program'] for c in m['cases']}):
                    row = {'branch': branch, 'candidate_index': index, 'candidate_id': proposal['id'], 'gate': gate, 'program': pid}
                    path = out/'compiled'/branch/str(index)/gate/f'{pid}.json'
                    try:
                        app = application(read(out/'parents'/f'{pid}.json'), read(out/'baselines'/f'{pid}.json'), ref,
                            body=proposal['repair_body'], monitor=proposal['monitor_expression'] if gate == 'generated' else MONITOR)
                    except (ValueError, TypeError, SyntaxError) as exc:
                        row.update(status='compilation_rejected', error_type=type(exc).__name__, reason=str(exc))
                    else:
                        rel = path.relative_to(out).as_posix(); apps[rel] = app
                        row.update(status='compiled', application_path=rel, application_digest=digest(app))
                    rows.append(row)
    return rows, apps


def run(out):
    m = verify(out, True); published(out, 'manifest.json'); published(PROOF.parent, PROOF.name)
    for path in DEPENDENCIES: published(path.parent, path.name)
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        ledger = BudgetLedger(out/'proposal-budget', m['proposal_limits'], owner=m['proposal_owner'], create=True)
        proposals, compiled = {}, []
        for branch in BRANCHES:
            result = propose((out/'planned'/branch/'request.json').read_bytes(), TOOL, out/'proposals'/branch,
                             ledger, validate_population, api_key=key, timeout_s=m['timeout_s'])
            if result['status'] == 'valid_proposal':
                rows, apps = compile_all(out, m, branch, read(out/'proposals'/branch/'submission.json'))
                for path, app in apps.items(): write_new(out/path, app)
                compiled.extend(rows)
            proposals[branch] = {'status': result['status'], 'result_sha256': sha(out/'proposals'/branch/'result.json')}
            print(json.dumps({'branch': branch, 'status': result['status'], 'tokens': result['tokens']}), flush=True)
        write_new(out/'compilations.json', compiled)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
            'proposals': proposals, 'compilations_sha256': sha(out/'compilations.json'),
            'compiled_files': {p.relative_to(out).as_posix(): sha(p) for p in (out/'compiled').rglob('*.json')}
                if (out/'compiled').exists() else {}, 'budget': ledger.summary()})


def audit(out, destination):
    m = verify(out, True); terminal = read(out/'results.json')
    with patch.object(model_audit, 'TOOL', TOOL), patch.object(model_audit, 'validate_population', validate_population):
        proof = model_audit.audit(out, limits=m['proposal_limits'], owner=m['proposal_owner'])
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget'] != proof['budget'] or proof['budget']['unsettled']
            or proof['budget']['consumed'] != m['proposal_limits'] or proof['model_attempts_verified'] != 2
            or terminal['compilations_sha256'] != sha(out/'compilations.json')):
        raise ValueError('complete two-request accounting required')
    reconstructed, covered, accepted = [], set(), 0
    for branch in BRANCHES:
        folder = out/'proposals'/branch; result = read(folder/'result.json')
        if (terminal['proposals'][branch] != {'status': result['status'], 'result_sha256': sha(folder/'result.json')}
                or (folder/'request.body.json').read_bytes() != (out/'planned'/branch/'request.json').read_bytes()):
            raise ValueError('actual request/terminal drift')
        if result['status'] == 'valid_proposal':
            value = validate_population(read(folder/'submission.json')); accepted += 1
            rows, apps = compile_all(out, m, branch, value); reconstructed.extend(rows)
            for path, app in apps.items():
                if app != read(out/path) or sha(out/path) != terminal['compiled_files'][path]:
                    raise ValueError('compiled proposal reconstruction differs')
                covered.add(path)
    if reconstructed != read(out/'compilations.json') or covered != set(terminal['compiled_files']):
        raise ValueError('unaccounted compilation')
    report = seal({'schema': 'grasp-recovery-refinement-audit-v1', 'complete_accounting': True,
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__), 'terminal_sha256': sha(out/'results.json'),
        'accepted_requests': accepted, 'candidate_programs': accepted*2, 'generation_audit': proof,
        'compilations': reconstructed, 'compiled': len(covered), 'native_attempts': 0,
        'raw_inputs': {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'inherited_costs': {k: read(out/'feedback.json')[k] for k in ('inherited_generation_costs', 'inherited_screen_costs')},
        'scope': m['scope'], 'learned_method_admitted': False})
    write_new(destination, report)
    print(json.dumps({k: report[k] for k in ('complete_accounting', 'accepted_requests', 'candidate_programs', 'compiled', 'native_attempts')}), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--prepare', action='store_true'); g.add_argument('--run', action='store_true'); g.add_argument('--audit', type=Path)
    a = p.parse_args(); out = a.out.resolve()
    if a.prepare: prepare(out)
    elif a.run: run(out)
    else: audit(out, a.audit.resolve())


if __name__ == '__main__': main()
