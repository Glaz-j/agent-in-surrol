"""Complete native outcomes and recorded public poses; no host fault schedule."""
import numpy as np

from repro.program_learning.artifacts import ROOT, read, sha, seal, verify_seal, digest
from repro.program_learning.analysis import python_cells
from repro.recovery_grasp_synthesis import feedback as historical
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR
from repro.recovery_discovery.ablation import SIMPLE_REPAIR, SIMPLE_MONITOR
from scripts import run_recovery_failure_distribution as screen
from .packing import pack, unpack, key

RUN = ROOT/'runs/recovery-failure-distribution-v1-20261116'
PROOF = ROOT/'results/recovery-failure-distribution-v1-20261116/final-audit.json'


def normalized(state):
    result = historical.normalized(state)
    result['tip_euler'] = list(state['tip_euler'])
    result['object_yaw'] = state['object_yaw']
    result['world_scale'] = state['world_scale']
    result['achieved_goal_minus_grasp_m'] = (
        (np.asarray(state['achieved_goal'])-np.asarray(state['grasp_point']))/state['world_scale']).tolist()
    if len(result['tip_euler']) != 3 or not np.isfinite(result['tip_euler']).all():
        raise ValueError('complete finite recorded tip orientation required')
    # These are public-pose features, not evaluator identity or absolute clock.
    if any(k in result for k in ('success', 'task', 'seed', 'step')): raise ValueError('forbidden state feature')
    return result


def trajectory(directory):
    value = historical.trajectory(directory)
    raw = read(directory/'public_trace.json')
    for motion in value['motions']:
        call = raw[motion['public_trace_index']]
        sides = motion.get('simultaneous_arms', [motion])
        for side in sides:
            arm = side['arm'] if 'arm' in side else call['arguments']['arm']
            before, after = call['before'][arm], call['after'][arm]
            side['before'], side['after'] = normalized(before), normalized(after)
            side['grasp_displacement_m'] = ((np.asarray(after['grasp_point'])-np.asarray(before['grasp_point']))/before['world_scale']).tolist()
    value['observations'] = [{'public_trace_index': i, 'requested_arm': call['arguments']['arm'],
                             'requested_step': call['arguments']['step'], 'state': normalized(call['returned']['state'])}
                            for i, call in enumerate(raw) if call['name'] == 'view_env_state']
    if len(value['observations']) != value['queries']:
        raise ValueError('all paid public state queries must remain in feedback')
    if sum(m['physical_steps'] for m in value['motions']) != value['steps']:
        raise ValueError('complete physical primitive coverage required')
    return value


def dataset():
    m = screen.verify(RUN); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(RUN/'results.json') or proof['auditor_sha256'] != sha(screen.__file__)):
        raise ValueError('complete audited distribution required; partial output cannot supply feedback')
    for path, expected in proof['raw_inputs'].items():
        if sha(RUN/path) != expected: raise ValueError('audited native evidence drift')
    index = {(r['arm'], r['case']): r for r in proof['records']}
    if len(index) != 192 or set(index) != {(a, c['id']) for a in m['arms'] for c in m['cases']}:
        raise ValueError('all 192 planned slots required')
    sources = {str(pid): [c['code'] for c in python_cells(read(screen.SOURCE/'parents'/f'{pid}.json')['responses'])]
               for pid in sorted({c['program'] for c in m['cases']})}
    cases, provenance = [], []
    for case_index, c in enumerate(m['cases']):
        row = {'case_index': case_index, 'program': c['program'],
               'condition': 'fault' if c['parameters']['enabled'] else 'clean', 'controllers': {}}
        provenance.append({'case_index': case_index, 'native_case': c['id'], 'program': c['program']})
        for arm in m['arms']:
            r = index[(arm, c['id'])]
            entry = {'supported': r['supported'], 'valid': r['valid'], 'steps': r['steps'], 'queries': r['queries']}
            if not r['supported']:
                entry['disposition'] = 'native_compilation_unsupported'
            elif not r['valid']:
                entry.update(disposition='invalid_execution', checks=r['checks'], runtime_errors=r['runtime_errors'])
            else:
                entry['trajectory'] = trajectory(RUN/arm/c['id'])
                entry['physical_recovery'] = r['physical_recovery']
            row['controllers'][arm] = entry
        cases.append(row)
    packed = pack(cases)
    if digest(unpack(packed)) != digest(cases): raise ValueError('packing changed complete feedback')
    payload = {'source_programs': sources, 'fixed_bodies': {
            'endpoint': {'body': SIMPLE_REPAIR, 'monitor_expression': SIMPLE_MONITOR},
            'regrasp': {'body': BODY, 'monitor_expression': MONITOR}},
        'controller_roles': {'original': 'Unchanged native source program.',
            'endpoint': 'Direct fixed endpoint recovery; no source binding update.',
            'regrasp': 'Direct fixed regrasp; no source binding update.',
            'xy_regrasp': 'The same fixed regrasp plus the previously published fixed xy binding policy; unsupported sources remain explicit.'},
        'execution_feedback': packed,
        'interpretation': 'state_index addresses states using state_columns; trajectory_index addresses trajectories. Every planned case is retained. All motion intervals and paid public queries of valid runs are present. Invalid/unsupported entries have no efficacy label. Poses use grasp-relative metres and recorded Euler angles. Per-step evaluator success, task/seed identity and host fault schedules are omitted. Episode success is the complete-task training outcome. This is whole-controller evidence, not local causal effect labels.'}
    return seal({'schema': 'complete-distribution-feedback-v1', 'primary_audit_sha256': sha(PROOF),
        'manifest_sha256': m['sha256'], 'files': {p.relative_to(ROOT).as_posix(): sha(p) for p in (
            ROOT/'repro/recovery_distribution_feedback/evidence.py', ROOT/'repro/recovery_distribution_feedback/packing.py',
            ROOT/'repro/recovery_grasp_synthesis/feedback.py')},
        'model_payload': payload, 'host_only_case_provenance': provenance,
        'packing': {'cases': len(cases), 'planned_slots': 192,
                    'raw_case_bytes': len(key(cases).encode()), 'packed_case_bytes': len(key(packed).encode()),
                    'payload_bytes': len(key(payload).encode()), 'round_trip_sha256': digest(cases)},
        'costs': proof['costs'], 'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Complete feedback preparation only. No generation request, proposed algorithm, model-context admission, or efficacy/transfer claim.'})
