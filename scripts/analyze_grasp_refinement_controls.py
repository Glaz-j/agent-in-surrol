"""Compare every refined controller with the complete single-tolerance control."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_grasp_screen.analysis import compare
from scripts import run_grasp_refinement_screen as screen
from scripts import run_grasp_tolerance_control as tolerance

SCREEN = ROOT/'runs/recovery-grasp-refinement-screen-v1-20261116'
SCREEN_PROOF = ROOT/'results/recovery-grasp-refinement-screen-v1-20261116/final-audit.json'
CONTROL = ROOT/'runs/recovery-grasp-tolerance-control-v1-20261116'
CONTROL_PROOF = ROOT/'results/recovery-grasp-tolerance-control-v1-20261116/final-audit.json'


def bound_raw(root, proof):
    for path, expected in proof['raw_inputs'].items():
        if sha(root/path) != expected: raise ValueError('audited raw evidence differs')


def recovery_witnesses(directory, repairs):
    trace = read(directory/'public_trace.json')
    physical = [(i, call) for i, call in enumerate(trace)
                if call['name'] in ('move_to', 'move_to_both', 'set_gripper')]
    witnesses = []
    for event in repairs:
        start, steps = event['step'], event['repair_steps']; stop = start+steps
        calls = [(i, call) for i, call in physical
                 if start <= call['before'][0]['step'] < call['after'][0]['step'] <= stop]
        actual = sum(c['after'][0]['step']-c['before'][0]['step'] for _, c in calls)
        if actual != steps: raise ValueError('repair event does not match physical call intervals')
        gains, losses = [], []
        for index, call in calls:
            for arm, (before, after) in enumerate(zip(call['before'], call['after'])):
                if before['holding'] == after['holding']: continue
                change = {'arm': arm, 'after_step': after['step'], 'trace_index': index, 'primitive': call['name']}
                (gains if after['holding'] else losses).append(change)
        witnesses.append({'start_step': start, 'end_step': stop, 'physical_steps': actual,
            'physical_call_indices': [i for i, _ in calls],
            'attachment_gains_at_call_boundaries': gains, 'attachment_losses_at_call_boundaries': losses,
            'remaining_steps_after': calls[-1][1]['after'][0]['steps_left'] if calls else None})
    return witnesses


def evidence():
    sm = screen.verify(SCREEN); sp = verify_seal(read(SCREEN_PROOF))
    if (not sp['complete_accounting'] or sp['manifest_sha256'] != sm['sha256']
            or sp['terminal_sha256'] != sha(SCREEN/'results.json')
            or sp['auditor_sha256'] != sha(screen.__file__) or len(sp['records']) != 48):
        raise ValueError('complete candidate screen required')
    bound_raw(SCREEN, sp)
    tm = verify_seal(read(CONTROL/'manifest.json')); tp = verify_seal(read(CONTROL_PROOF))
    if (not tp['complete_accounting'] or tp['manifest_sha256'] != tm['sha256']
            or tp['auditor_sha256'] != sha(tolerance.__file__) or tm['implementation'] != tolerance.implementation()
            or sm['cases'] != tm['cases']):
        raise ValueError('complete exactly paired tolerance control required')
    for root, paths in ((CONTROL, tm['inputs']), (ROOT, tm['external_inputs'])):
        for path, expected in paths.items():
            if sha(root/path) != expected: raise ValueError('control plan drift')
    folder = CONTROL_PROOF.parent
    base = verify_seal(read(folder/'base-audit.json'))
    native = verify_seal(read(folder/'native-audit.json'))
    runtime = verify_seal(read(folder/'runtime-audit.json'))
    if (tp['base_audit_sha256'] != sha(folder/'base-audit.json')
            or base['native_audit_sha256'] != sha(folder/'native-audit.json')
            or tp['runtime_audit_sha256'] != sha(folder/'runtime-audit.json')
            or runtime['primary_audit_sha256'] != sha(folder/'native-audit.json')
            or native['terminal_sha256'] != sha(CONTROL/'results.json')):
        raise ValueError('control native/runtime proof drift')
    bound_raw(CONTROL, native)
    return sm, sp, tp


def analyze():
    manifest, sp, tp = evidence(); ids = {c['id'] for c in manifest['cases']}
    controls = read(CONTROL/'matrices/regrasp_xy.json')
    if set(controls) != ids: raise ValueError('control coverage differs')
    baseline = {cid: {'valid': bool(row['valid'] and tp['valid_program_execution'] and tp['comparison_valid']),
                     'success': row['result']['success'], 'steps': row['result']['env_steps'],
                     'queries': row['result']['public_state_queries']} for cid, row in controls.items()}
    rows = []
    for arm in manifest['arms']:
        records = {r['case']: r for r in sp['records'] if r['arm'] == arm}
        if set(records) != ids: raise ValueError('candidate coverage differs')
        table, physical = {}, []
        for cid, r in records.items():
            table[cid] = {'valid': bool(r['supported'] and r['qualified']),
                          'success': bool(r.get('qualified_success')), 'steps': r.get('steps'), 'queries': r.get('queries')}
            a, b = SCREEN/arm/cid/'actions.json', CONTROL/'regrasp_xy'/cid/'actions.json'
            repairs = r.get('repairs', [])
            physical.append({'case': cid, 'repair_invocations': len(repairs),
                'positive_step_invocations': sum(e['repair_steps'] > 0 for e in repairs),
                'repair_steps': sum(e['repair_steps'] for e in repairs),
                'recovery_witnesses': recovery_witnesses(SCREEN/arm/cid, repairs) if r.get('qualified') else None,
                'same_action_bytes_as_tolerance': sha(a) == sha(b) if a.exists() and b.exists() else None})
        comparison = compare(table, baseline)
        rows.append({'arm': arm, 'screen_summary': sp['summaries'][arm],
            'comparison_with_tolerance_xy': comparison,
            'passes_original_expansion_gate': arm in sp['transfer_candidates'],
            'passes_both_development_gates': bool(arm in sp['transfer_candidates'] and comparison['transfer_screen_warranted']),
            'physical': physical,
            'all_actions_equal_to_tolerance': all(r['same_action_bytes_as_tolerance'] is True for r in physical)})
    return seal({'schema': 'grasp-refinement-simple-control-comparison-v1',
        'script_sha256': sha(__file__), 'screen_audit_sha256': sha(SCREEN_PROOF),
        'control_audit_sha256': sha(CONTROL_PROOF), 'complete_accounting': True,
        'original_expansion_candidates': sp['transfer_candidates'], 'controllers': rows,
        'above_simple_control_candidates': [r['arm'] for r in rows if r['passes_both_development_gates']],
        'tolerance_summaries': tp['summaries'], 'tolerance_effect': tp['reference_comparisons'],
        'costs': {'candidate_screen': sp['costs'], 'tolerance_control': tp['costs'],
                  'current_generation_calls': sp['inherited_generation_calls'],
                  'current_generation_tokens': sp['inherited_generation_tokens'],
                  'earlier_iterations': sp['inherited_first_iteration_costs']},
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Complete exposed six-case development comparisons. Different trajectories do not prove novelty; passing either gate does not establish source transfer, independent discovery stability, or feedback necessity.',
        'learned_method_admitted': False})


def markdown(report):
    verify_seal(report)
    lines = ['# Complete refined-recovery comparison with a stronger simple control', '',
        'All controller rows refer to the same six exposed development cases: three tasks, each clean and disturbed.', '',
        '| Controller | Clean | Fault | Steps, all six | Queries, all six |',
        '|---|---:|---:|---:|---:|']
    control = report['tolerance_summaries']['regrasp_xy']
    lines.append(f"| Fixed regrasp, 0.5 mm contact tolerance + xy | {control['clean_successes']}/3 | {control['fault_successes']}/3 | {control['steps']} | {control['queries']} |")
    for row in report['controllers']:
        s = row['screen_summary']
        lines.append(f"| {row['arm']} | {s['clean_successes']}/3 | {s['fault_successes']}/3 | {s['steps']} | {s['queries']} |")
    lines += ['', 'Total episode costs include failures and are accounting, not an efficiency claim.', '',
        '| Controller | Common successes | Paired steps: candidate / control | Paired queries: candidate / control | Added completions | Regressions |',
        '|---|---:|---:|---:|---:|---:|']
    for row in report['controllers']:
        c = row['comparison_with_tolerance_xy']; a, b = c['paired_success_costs']['candidate'], c['paired_success_costs']['baseline']
        lines.append(f"| {row['arm']} | {len(c['paired_success_cases'])} | {a['steps']} / {b['steps']} | {a['queries']} / {b['queries']} | {len(c['gains'])} | {len(c['regressions'])} |")
    lines += ['', 'Original development gate: '+(', '.join(report['original_expansion_candidates']) or 'no candidate')+'.', '',
        'Candidates additionally exceeding the tolerance control: '+(', '.join(report['above_simple_control_candidates']) or 'none')+'.', '',
        'The JSON comparison retains every case, validity label, recovery interval, observed attachment transition, cost and trajectory-equality check. Physical-call boundary observations do not describe every simulator substep.', '',
        'This is one adaptive development chain, not independent synthesis stability or source transfer. Neither passing a gate nor using execution feedback proves novelty or feedback necessity.', '']
    return '\n'.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    args = p.parse_args(); report = analyze(); write_new(args.out, report)
    print(json.dumps({k: report[k] for k in ('complete_accounting', 'original_expansion_candidates',
                                         'above_simple_control_candidates', 'tolerance_summaries')}), flush=True)


if __name__ == '__main__': main()
