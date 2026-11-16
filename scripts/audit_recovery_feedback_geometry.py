"""Test whether old, actually submitted feedback already encodes translation."""
import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.recovery_grasp_synthesis.feedback import normalized, trajectory
from repro.recovery_grasp_refinement.packing import unpack
from scripts import run_grasp_recovery_refinement_v2 as generation
from scripts.analyze_suffix_control_context import analyze as context_analysis, RUN, PROOF

OLD = ROOT/'runs/recovery-grasp-refinement-v2-20261116'
OLD_PROOF = ROOT/'results/recovery-grasp-refinement-v2-20261116/final-audit.json'
NORMALIZER = ROOT/'repro/recovery_grasp_synthesis/feedback.py'
TOLERANCE_M = 1e-10


def vector(value):
    if not isinstance(value, (list, tuple)) or len(value) != 3 or any(
            type(x) not in (int, float) or not math.isfinite(x) for x in value):
        raise ValueError('finite numeric three-vector required')
    return list(value)


def subtract(a, b): return [x-y for x, y in zip(vector(a), vector(b))]


def translation_under_stationary_goal(before, after):
    """Use only old feedback fields; the stationary-goal assumption is external."""
    grasp = subtract(before['desired_goal_minus_grasp_m'], after['desired_goal_minus_grasp_m'])
    result = {'grasp_point': grasp}
    for name in ('tip_pos', 'object_pos'):
        relative = subtract(after[name+'_minus_grasp_m'], before[name+'_minus_grasp_m'])
        result[name] = [a+b for a, b in zip(relative, grasp)]
    return result


def interval(before, after, encoded_before, encoded_after):
    if normalized(before) != encoded_before or normalized(after) != encoded_after:
        raise ValueError('encoded states differ from the old submitted representation')
    scale = before['world_scale']
    if type(scale) not in (int, float) or not math.isfinite(scale) or scale <= 0 or scale != after['world_scale']:
        raise ValueError('one positive constant world scale required')
    prediction = translation_under_stationary_goal(encoded_before, encoded_after)
    actual = {name: [x/scale for x in subtract(after[name], before[name])] for name in prediction}
    goal_drift = [x/scale for x in subtract(after['desired_goal'], before['desired_goal'])]
    errors = {name: max(abs(a-b) for a, b in zip(prediction[name], actual[name])) for name in prediction}
    # Without a stationary goal, all predictions have an error of -goal drift.
    identity_error = max(abs(prediction[name][i]-actual[name][i]+goal_drift[i])
                         for name in prediction for i in range(3))
    if identity_error > TOLERANCE_M:
        raise ValueError('relative-geometry identity failed')
    return {'start_step': before['step'], 'end_step': after['step'], 'arm': before['arm'],
            'goal_displacement_m': goal_drift, 'stationary_goal': max(map(abs, goal_drift)) <= TOLERANCE_M,
            'reconstructed_translation_m': prediction, 'actual_translation_m': actual,
            'reconstruction_max_error_m': errors, 'identity_max_error_m': identity_error}


def intervals(directory, encoded):
    raw = read(directory/'public_trace.json')
    expected = trajectory(directory)
    if encoded != expected:
        raise ValueError('full trajectory differs from the submitted feedback')
    physical = [(i, c) for i, c in enumerate(raw) if c['name'] != 'view_env_state']
    if len(physical) != len(encoded['motions']):
        raise ValueError('physical call coverage differs')
    rows = []
    for (index, call), motion in zip(physical, encoded['motions']):
        if motion['public_trace_index'] != index or motion['name'] != call['name']:
            raise ValueError('source public-call mapping differs')
        if call['name'] == 'move_to_both':
            members = motion['simultaneous_arms']
            if [m['arm'] for m in members] != [0, 1]: raise ValueError('both-arm coverage required')
        elif call['name'] in ('move_to', 'set_gripper'):
            members = [{'arm': call['arguments']['arm'], 'before': motion['before'], 'after': motion['after']}]
        else: raise ValueError('unknown physical API')
        for member in members:
            arm = member['arm']
            rows.append({'public_trace_index': index, 'primitive': call['name'],
                         **interval(call['before'][arm], call['after'][arm], member['before'], member['after'])})
    return rows


def bind(root, proof_path):
    proof = verify_seal(read(proof_path)); manifest = verify_seal(read(root/'manifest.json'))
    if (not proof['complete_accounting'] or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(root/'results.json')):
        raise ValueError('complete audited source required')
    if 'comparison_valid' in proof and not proof['comparison_valid']:
        raise ValueError('source native comparisons must qualify')
    for path, value in proof['raw_inputs'].items():
        if sha(root/path) != value: raise ValueError('raw source evidence drift')
    return proof, manifest


def describe(rows):
    intervals_ = [i for row in rows for i in row['intervals']]
    return {'trajectories': len(rows), 'arm_intervals': len(intervals_),
            'moving_goal_intervals': sum(not i['stationary_goal'] for i in intervals_),
            'grasp_drift_at_least_one_mm_intervals': sum(max(map(abs, i['actual_translation_m']['grasp_point'])) >= .001
                                                       for i in intervals_),
            'max_reconstruction_error_m': {name: max(i['reconstruction_max_error_m'][name] for i in intervals_)
                                           for name in ('grasp_point', 'tip_pos', 'object_pos')},
            'all_translations_reconstruct_under_verified_stationary_goal': all(
                i['stationary_goal'] and max(i['reconstruction_max_error_m'].values()) <= TOLERANCE_M for i in intervals_)}


def analyze():
    manifest = generation.verify(OLD)
    gp, _ = bind(OLD, OLD_PROOF)
    if gp['accepted_requests'] != 2 or gp['auditor_sha256'] != sha(generation.__file__):
        raise ValueError('complete corrected two-branch generation required')
    if manifest['implementation']['synthesis'][NORMALIZER.relative_to(ROOT).as_posix()] != sha(NORMALIZER):
        raise ValueError('old feedback implementation drift')
    planned = OLD/'planned/matched/request.json'; actual = OLD/'proposals/matched/request.body.json'
    if planned.read_bytes() != actual.read_bytes(): raise ValueError('wire request differs')
    request = read(actual)
    if len(request['messages']) != 2 or request['messages'][1]['role'] != 'user':
        raise ValueError('unexpected message structure')
    cases = unpack(json.loads(request['messages'][1]['content'])['execution_feedback'])
    if cases != read(OLD/'feedback.json')['cases'] or len(cases) != 6:
        raise ValueError('complete six-case actual feedback required')
    sources = {}
    for name, proof_name in (
            ('recovery-gripper-fault-controls-v1-20261116', 'final-audit.json'),
            ('recovery-grasp-repair-pilot-v2-20261116', 'native-audit.json'),
            ('recovery-grasp-synthesis-screen-v1-20261116', 'final-audit.json')):
        root, proof_path = ROOT/'runs'/name, ROOT/'results'/name/proof_name
        proof, m = bind(root, proof_path)
        sources[name] = (root, proof, m, proof_path)
    fixed, pilot, screen = list(sources.values())
    rows, rejected = [], []
    for case in cases:
        planned_cases = [c for c in pilot[2]['cases'] if c['program'] == case['program']
                         and bool(c['parameters']['enabled']) == (case['condition'] == 'fault')]
        if len(planned_cases) != 1: raise ValueError('ambiguous source case')
        cid = planned_cases[0]['id']
        for key, root, arm in (('xy_endpoint_control', fixed[0], 'xy'),
                               ('regrasp_no_binding_update', pilot[0], 'regrasp'),
                               ('regrasp_with_xy', pilot[0], 'regrasp_xy')):
            directory = root/arm/cid
            rows.append({'feedback_case': cid, 'feedback_key': key,
                         'source': directory.relative_to(ROOT).as_posix(),
                         'trace_sha256': sha(directory/'public_trace.json'),
                         'intervals': intervals(directory, case[key])})
        for arm, entry in case['first_round_candidates'].items():
            source_record = next(r for r in screen[1]['records'] if r['case'] == cid and r['arm'] == arm)
            if not entry['supported']:
                if source_record['supported']: raise ValueError('rejection differs from source audit')
                rejected.append({'case': cid, 'arm': arm, 'reason': entry['reason']})
                continue
            if not entry['qualified'] or not source_record['qualified']:
                raise ValueError('invalid candidate does not provide a physical label')
            directory = screen[0]/arm/cid
            rows.append({'feedback_case': cid, 'feedback_key': arm,
                         'source': directory.relative_to(ROOT).as_posix(),
                         'trace_sha256': sha(directory/'public_trace.json'),
                         'intervals': intervals(directory, entry['trajectory'])})
    if len(rows) != 30 or len(rejected) != 12:
        raise ValueError('complete supplied trajectory/rejection inventory differs')
    context = context_analysis(); latest = verify_seal(read(PROOF)); recent = []
    if not latest['comparison_valid']: raise ValueError('complete valid latest study required')
    for record in latest['records']:
        directory = RUN/record['arm']/record['case']
        recent.append({'controller': record['arm'], 'case': record['case'],
                       'trace_sha256': sha(directory/'public_trace.json'),
                       'intervals': intervals(directory, trajectory(directory))})
    return seal({'schema': 'old-feedback-translation-recoverability-v1', 'script_sha256': sha(__file__),
                 'normalizer_sha256': sha(NORMALIZER), 'generation_audit_sha256': sha(OLD_PROOF),
                 'actual_matched_request_sha256': sha(actual),
                 'source_audits': {item[3].relative_to(ROOT).as_posix(): sha(item[3]) for item in sources.values()},
                 'latest_audit_sha256': sha(PROOF), 'latest_context_analysis_sha256': context['sha256'],
                 'tolerance_m': TOLERANCE_M, 'supplied_feedback': {'summary': describe(rows), 'trajectories': rows,
                                                                  'rejected_entries': rejected},
                 'latest_study_reencoded': {'summary': describe(recent), 'trajectories': recent},
                 'new_native_attempts': 0, 'new_model_calls': 0,
                 'scope': 'The historical matched wire request and the entire latest fixed-controller cohort. '
                          'Translation is reconstructed only from old goal/tip/object-relative-to-grasp vectors, '
                          'conditional on a stationary goal verified against the raw state. This is not a general '
                          'observability theorem, an orientation reconstruction, evidence that the model inferred '
                          'these quantities, or proof that feedback representation cannot affect learning.'})


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); report = analyze(); write_new(args.out, report)
    print(json.dumps({key: report[key]['summary'] for key in ('supplied_feedback', 'latest_study_reencoded')}), flush=True)


if __name__ == '__main__': main()
