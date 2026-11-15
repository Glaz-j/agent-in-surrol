"""One paid Astra initialization request from audited recovery coverage."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, seal, verify_seal, digest
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes, propose
from repro.repair.generation import MAX_REQUEST_BYTES
from repro.monitor_evolution.transport import public_cells
from repro.recovery_joint.proposal import SYSTEM, TOOL, validate_population
from repro.recovery_joint.compiler import application, body_digest
from repro.recovery_joint.model_audit import audit as model_audit
from scripts.run_adaptive_monitor_factorial import implementation as native_implementation
from scripts.run_recovery_fixed_pool import published
from repro.paired.suite import suite_lock

COVERAGE = ROOT/'runs/recovery-checkpoint-coverage-v1-20261115'
AUDIT = ROOT/'results/recovery-checkpoint-coverage-v1-20261115/final-audit.json'
HISTORICAL = ROOT/'runs/recovery-winner-ablation-historical-v1-20261115'
PRIOR = ROOT/'runs/adaptive-monitor-factorial-v1-20261112'
CONTEXT = ROOT/'runs/recovery-independent-search-v1-20261115/training-context.json'
PROTOCOL = ROOT/'docs/recovery-joint-initial-proposals-v1.md'


def implementation():
    paths = [Path(__file__).resolve(), ROOT/'repro/recovery_joint/__init__.py',
             ROOT/'repro/recovery_joint/proposal.py', ROOT/'repro/recovery_joint/compiler.py',
             ROOT/'repro/recovery_joint/applicability.py', ROOT/'repro/recovery_joint/model_audit.py']
    return {'native_base': native_implementation(),
            'body_generation': {p.relative_to(ROOT).as_posix(): sha(p) for p in paths}}


def evidence_view():
    audit = read(AUDIT)
    cm = verify_seal(read(COVERAGE/'manifest.json'))
    if (not audit['audit_valid'] or not audit['complete_valid'] or audit['manifest_sha256'] != cm['sha256']
            or audit['terminal_sha256'] != sha(COVERAGE/'results.json')):
        raise ValueError('complete matching coverage audit required')
    for rel, expected in cm['inputs'].items():
        if sha(COVERAGE/rel) != expected:
            raise ValueError('coverage inputs changed')
    controls, plan = read(COVERAGE/'controls.json'), read(COVERAGE/'plan.json')
    planned = {p['id']: p for p in plan}
    checks = [f for f in audit['findings'] if f['action'] == 'check']
    if len(checks) != 39 or any(f['sample'] is None for f in checks):
        raise ValueError('all 39 single-check labels required')
    plans = read(HISTORICAL/'plans.json')
    sources = {}
    for entry in controls.values():
        sources[str(entry['case']['program'])] = public_cells(entry['program'])
    return {'api_reference': read(CONTEXT)['api_reference'], 'native_horizon': 50,
            'source_programs_with_fixed_actions_and_layout': sources,
            'historical_candidate': plans['full']['candidate'],
            'future_fixed_base_candidate': plans['actions_simple']['candidate'],
            'used_candidate_ids': ['seed_simple', 'seed_historical'],
            'development_cases': [e['case'] for e in controls.values()],
            'historical_checks': [{'case': f['case'], 'checkpoint': f['checkpoint'],
                                   'control_success': f['control_success'], 'probe_success': f['probe_success'],
                                   'utility_change': f['sample']['value'], 'old_selected': f['old_selected'],
                                   'point': planned[f['id']]['point']} for f in checks],
            'evidence_scope': 'Exposed historical development cases. These checks used the OLD historical '
                              'monitor and repair body. They are not unconditional labels for new code. '
                              'All future changed bodies need their own paid fresh-state probes and validation.',
            'objective': 'Propose two distinct transferable recovery behaviors. Diagnose the PegTransfer '
                         'mixed case where all tested single checks failed, while preserving already useful '
                         'continuations and avoiding unnecessary recovery. No claimed gains without native execution.'}


def prepare(out):
    view = evidence_view()
    raw = request_bytes([{'role': 'system', 'content': SYSTEM},
                         {'role': 'user', 'content': json.dumps(view, ensure_ascii=False, sort_keys=True)}], TOOL)
    if len(raw) > MAX_REQUEST_BYTES:
        raise ValueError('initial proposal context exceeds request cap')
    inputs = [AUDIT, COVERAGE/'manifest.json', COVERAGE/'controls.json', COVERAGE/'plan.json',
              COVERAGE/'results.json', HISTORICAL/'plans.json', CONTEXT, PROTOCOL]
    inputs += [PRIOR/'parents'/f'{i}.json' for i in range(3)]
    out.mkdir(parents=True, exist_ok=False)
    write_new(out/'view.json', view)
    with (out/'request.planned.json').open('xb') as stream:
        stream.write(raw)
    write_new(out/'manifest.json', seal({
        'schema': 'recovery-joint-initial-proposals-v1', 'implementation': implementation(),
        'inputs': {name: sha(out/name) for name in ('view.json', 'request.planned.json')},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in inputs},
        'proposal_limits': {'rollout': 0, 'model_call': 1},
        'proposal_owner': 'recovery_joint_initial_proposals_v1', 'timeout_s': 300,
        'native_attempts': 0, 'used_candidate_ids': view['used_candidate_ids'],
        'scope': 'One paid initialization request from exposed audited development evidence. '
                 'No native execution, no automatic retry, not an independent search or algorithm result.'}))
    print(json.dumps({'prepared': True, 'request_bytes': len(raw), 'model_calls_max': 1, 'native_attempts': 0}))


def verify(out):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation():
        raise ValueError('generation implementation drift')
    for root, entries in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for rel, expected in entries.items():
            if sha(root/rel) != expected:
                raise ValueError('frozen generation input drift: '+rel)
    if read(out/'view.json') != evidence_view():
        raise ValueError('prompt evidence reconstruction differs')
    expected = request_bytes([{'role': 'system', 'content': SYSTEM},
                              {'role': 'user', 'content': json.dumps(read(out/'view.json'), ensure_ascii=False, sort_keys=True)}], TOOL)
    if (out/'request.planned.json').read_bytes() != expected:
        raise ValueError('planned generation request differs')
    return m


def compilations(out, submission):
    base = read(HISTORICAL/'plans.json')['actions_simple']['candidate']
    ref = {'path': (out/'proposals/0/submission.json').relative_to(ROOT).as_posix(),
           'sha256': sha(out/'proposals/0/submission.json')}
    result = {}
    for body in submission['bodies']:
        rows = {}
        for pid in range(3):
            try:
                rows[str(pid)] = {'status': 'compiled', 'application': application(read(PRIOR/'parents'/f'{pid}.json'),
                    base, ref, body=body['repair_body'], candidate_id=body['id'], fixed_monitor='True')}
            except (ValueError, TypeError, SyntaxError) as exc:
                rows[str(pid)] = {'status': 'compilation_rejected', 'error_type': type(exc).__name__}
        result[body['id']] = {'body_sha256': body_digest(body['repair_body']), 'parents': rows}
    return result


def run(out):
    m = verify(out)
    published(out, 'manifest.json')
    key = Path('/home/robotics/.config/pyrua-surrol/bridge-token').read_text().strip()
    with suite_lock(out):
        ledger = BudgetLedger(out/'proposal-budget', m['proposal_limits'], owner=m['proposal_owner'], create=True)
        result = propose((out/'request.planned.json').read_bytes(), TOOL, out/'proposals/0', ledger,
                         lambda value: validate_population(value, used_ids=m['used_candidate_ids']),
                         api_key=key, timeout_s=m['timeout_s'])
        compiled = compilations(out, read(out/'proposals/0/submission.json')) if result['status'] == 'valid_proposal' else {}
        write_new(out/'compilations.json', compiled)
        write_new(out/'results.json', {'status': 'finished', 'manifest_sha256': m['sha256'],
                                      'proposal_result_sha256': sha(out/'proposals/0/result.json'),
                                      'compilations_sha256': sha(out/'compilations.json'), 'budget': ledger.summary()})
    print(json.dumps({'proposal_status': result['status'], 'candidate_count': len(compiled),
                      'native_attempts': 0, 'tokens': result['tokens']}))


def report(out, destination):
    m = verify(out)
    terminal = read(out/'results.json')
    proof = model_audit(out, limits=m['proposal_limits'], owner=m['proposal_owner'])
    r = read(out/'proposals/0/result.json')
    if (terminal['manifest_sha256'] != m['sha256'] or terminal['budget'] != proof['budget']
            or terminal['proposal_result_sha256'] != sha(out/'proposals/0/result.json')
            or terminal['compilations_sha256'] != sha(out/'compilations.json')
            or proof['budget']['unsettled'] or proof['budget']['consumed'] != m['proposal_limits']
            or proof['model_attempts_verified'] != 1
            or (out/'proposals/0/request.body.json').read_bytes() != (out/'request.planned.json').read_bytes()):
        raise ValueError('generation terminal accounting differs')
    compiled = {}
    if r['status'] == 'valid_proposal':
        value = validate_population(read(out/'proposals/0/submission.json'), used_ids=m['used_candidate_ids'])
        compiled = compilations(out, value)
    if compiled != read(out/'compilations.json'):
        raise ValueError('native compilation reconstruction differs')
    result = {'schema': 'recovery-joint-initial-proposals-audit-v1', 'audit_valid': True,
              'complete_valid': proof['unknown_token_attempts'] == 0, 'manifest_sha256': m['sha256'],
              'terminal_sha256': sha(out/'results.json'), 'auditor_sha256': sha(__file__),
              'generation_audit': proof, 'proposal_status': r['status'],
              'compilable_bodies': [bid for bid, rows in compiled.items() if all(v['status'] == 'compiled' for v in rows['parents'].values())],
              'new_native_attempts': 0, 'new_model_attempts': 1, 'scope': m['scope']}
    write_new(destination, result)
    print(json.dumps({k: result[k] for k in ('audit_valid', 'complete_valid', 'proposal_status', 'compilable_bodies')}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--run', action='store_true')
    group.add_argument('--report', type=Path)
    args = parser.parse_args()
    out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'):
        raise ValueError('generation run must be inside repository runs')
    if args.run:
        run(out)
    elif args.report:
        report(out, args.report.resolve())
    else:
        prepare(out)


if __name__ == '__main__':
    main()
