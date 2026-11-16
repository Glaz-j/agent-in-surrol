"""Prepare explicitly lossy complete-cohort evidence and check the real byte cap."""
import argparse
import copy
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new, digest
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import MAX_REQUEST_BYTES
from repro.recovery_distribution_feedback.packing import unpack
from repro.recovery_feedback_projection.projection import project, key
from repro.recovery_feedback_projection.validation import verify_projection
from repro.recovery_grasp_synthesis.proposal import SYSTEM, TOOL

SOURCE = ROOT/'results/recovery-failure-distribution-v1-20261116/complete-feedback.json'
PRIMARY = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'
PROGRESS = ROOT/'results/recovery-motion-progress-control-v1-20261116/final-audit.json'
CONTROL = ROOT/'repro/recovery_motion_progress/control.py'


def checked_audit(path, run, auditor):
    proof = verify_seal(read(path)); manifest = verify_seal(read(run/'manifest.json'))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(run/'results.json')
            or proof['auditor_sha256'] != sha(auditor)):
        raise ValueError('complete bound native study required')
    for name, expected in proof['raw_inputs'].items():
        if sha(run/name) != expected: raise ValueError('audited raw input changed')
    return proof, manifest


def prepare():
    full = verify_seal(read(SOURCE))
    primary, manifest = checked_audit(PRIMARY, ROOT/'runs/recovery-failure-distribution-v1-20261116',
        ROOT/'scripts/run_recovery_failure_distribution.py')
    progress, progress_manifest = checked_audit(PROGRESS, ROOT/'runs/recovery-motion-progress-control-v1-20261116',
        ROOT/'scripts/run_motion_progress_control.py')
    if (full['primary_audit_sha256'] != sha(PRIMARY) or full['manifest_sha256'] != manifest['sha256']
            or full['costs'] != primary['costs'] or manifest['cases'] != progress_manifest['cases']):
        raise ValueError('source feedback and native audits disagree')
    for name, expected in full['files'].items():
        if sha(ROOT/name) != expected: raise ValueError('source feedback implementation changed')
    source = unpack(full['model_payload']['execution_feedback'])
    if digest(source) != full['packing']['round_trip_sha256']:
        raise ValueError('source feedback round-trip differs')
    payload = copy.deepcopy(full['model_payload'])
    projection, report = project(source)
    verified = verify_projection(source, projection)
    if verified != report['coverage'] or verified != dict(cases=48, slots=192,
            valid_trajectories=184, unsupported=8, invalid=0, physical_intervals=1571,
            physical_steps=7602, paid_queries=2143):
        raise ValueError('full source coverage required')
    payload['execution_feedback'] = projection
    payload['interpretation'] = (
        'All 48 cases and 192 original-controller slots are retained, with all physical intervals of 184 valid runs. '
        'Read execution_feedback numeric_encoding, precision and omissions before interpreting numbers. '
        'Paid-query observation snapshots are omitted; exact query costs remain. Source Python is unchanged. '
        'Case/program IDs are training correspondence keys, not deployment inputs. No host fault timing or seeds are supplied. '
        'Whole-episode success labels are not local causal repair labels. Physical-boundary states are recorded training evidence, '
        'not free observations available to a deployed controller. Additional progress-comparator feedback is explicitly summary-only.')
    by_id = {r['case']: r for r in progress['records']}
    if len(by_id) != 48 or set(by_id) != {c['id'] for c in manifest['cases']}:
        raise ValueError('complete progress comparator required')
    summaries = []
    for index, case in enumerate(manifest['cases']):
        row = by_id[case['id']]; decision = row['decision_audit']
        if not row['valid']: raise ValueError('invalid comparator cannot get an efficacy label')
        summaries.append([index, int(row['success']), row['steps'], row['queries'],
            decision['paid_probes'], decision['holding_stagnation_stops'],
            decision['zero_step_repeated_target_returns']])
    payload['stronger_fixed_comparator'] = {
        'role': 'The same fixed regrasp/source programs with the following host motion wrapper. This is a fixed baseline to beat, not a learned result.',
        'wrapper_python': CONTROL.read_text(encoding='utf-8'),
        'columns': ['case_index', 'success_0_or_1', 'steps', 'queries', 'paid_probes', 'early_stops', 'zero_step_repeat_returns'],
        'all_48_outcomes': summaries,
        'scope': 'All outcomes and costs are shown; detailed motion intervals and query snapshots for this additional comparator are not in this projection. Three gains over regrasp occur in one source program. One follows an identical post-fault prefix; two also change fixed-clock fault exposure. Early stops and suppressed repeats are not individually causal labels. No transfer or learned applicability claim.'}
    # Envelope check only. This does not send the request, reserve model budget,
    # or adopt this historical synthesis contract for the next experiment.
    request = request_bytes([{'role': 'system', 'content': SYSTEM},
        {'role': 'user', 'content': key(payload)}], TOOL)
    if len(request) > MAX_REQUEST_BYTES:
        raise ValueError('complete projected evidence still exceeds the local request cap')
    files = [Path(__file__), ROOT/'repro/recovery_feedback_projection/projection.py',
        ROOT/'repro/recovery_feedback_projection/validation.py',
        ROOT/'repro/recovery_distribution_feedback/packing.py',
        ROOT/'repro/recovery_grasp_synthesis/proposal.py', ROOT/'repro/program_learning/proposals.py',
        ROOT/'repro/repair/generation.py', CONTROL]
    return seal({'schema': 'complete-cohort-feedback-projection-v1',
        'source_feedback_sha256': sha(SOURCE), 'primary_audit_sha256': sha(PRIMARY),
        'progress_audit_sha256': sha(PROGRESS),
        'implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in files},
        'model_payload': payload, 'verification': {**report, 'verified_against_all_retained_source_fields': True,
            'stronger_comparator_cases': 48, 'stronger_comparator_successes': sum(r[1] for r in summaries)},
        'envelope_preflight': {'request_bytes': len(request), 'local_limit_bytes': MAX_REQUEST_BYTES,
            'request_sha256': __import__('hashlib').sha256(request).hexdigest(),
            'system_tool_reference': 'repro/recovery_grasp_synthesis/proposal.py',
            'transmitted': False, 'provider_context_capacity_verified': False},
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Explicitly lossy evidence projection with complete case/physical-interval coverage for the 184-attempt source and complete outcome-only coverage for the 48-attempt stronger comparator. Local wire-byte preflight only, not a generated algorithm or prospective search protocol.'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); result = prepare(); write_new(args.out, result)
    print(key({'verification': result['verification'], 'envelope_preflight': result['envelope_preflight']}))
