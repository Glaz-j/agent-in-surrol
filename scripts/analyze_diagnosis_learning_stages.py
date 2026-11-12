"""Post-hoc search/selection/transfer accounting and stopping-opportunity audit."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, verify_seal, write_new
from repro.program_learning.active import ActiveDiagnosis, entropy
from repro.diagnosis_operator.learning import BRANCHES, pair_value
from scripts.report_monitor_factorial import need


def analyze(out, audit_path, final_analysis_path):
    inputs = {}

    def bound(path):
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        return read(path)

    audit = bound(audit_path)
    manifest = verify_seal(bound(out/'manifest.json'))
    results = bound(out/'results.json')
    final = bound(final_analysis_path)
    need(audit['audit_valid'] and audit['complete_valid'] and audit['search_verified'], 'complete audited study required')
    need(audit['manifest_sha256'] == manifest['sha256'] and audit['results_sha256'] == sha(out/'results.json'), 'audited study drift')
    need(audit['auditor_sha256'] == sha(ROOT/'scripts/report_diagnosis_operator_factorial.py'), 'auditor drift')
    need(final['audit_sha256'] == sha(audit_path) and final['results_sha256'] == sha(out/'results.json'), 'final analysis lineage differs')
    need(final['analysis_sha256'] == sha(ROOT/'scripts/analyze_diagnosis_operator_factorial.py'), 'final analyzer drift')
    branches, observations = [], []
    for branch in BRANCHES:
        path = out/'learning'/branch/'search-result.json'
        selection = results['selections'][branch]
        need(sha(path) == selection['search_result_sha256'], 'search evidence differs from audited selection')
        search = bound(path)
        records = {r['id']: r for r in search['records']}
        need(len(records) == len(search['records']) == audit['branch_pairs'][branch] == 12, 'expected complete twelve-pair branch')
        visited, active_rows = set(), []
        for stage_index, stage in enumerate(manifest['schedule'][branch]):
            stage_value = bound(out/'learning'/branch/f'stage{stage_index}.json')
            need(stage_value['stage'] == stage, 'stage schedule differs')
            for program in range(3):
                models = stage_value['prediction_model']
                diagnosis = ActiveDiagnosis(models[f'p{program}']) if models else None
                remaining = 100*len(stage['pairs'])
                for position, pair_index in enumerate(stage['pairs']):
                    identifier = f'{branch}/p{program}/pair{pair_index}'
                    need(identifier in records and identifier not in visited, 'missing or repeated paired observation')
                    visited.add(identifier)
                    record = records[identifier]
                    folder = out/'acquisition'/branch/f'stage{stage_index}'/f'p{program}'/f'pair{pair_index}'
                    need(bound(folder/'pair.json') == record, 'paired record drift')
                    decision = bound(folder/'decision.json')
                    need(sha(folder/'decision.json') == record['decision_sha256'], 'decision drift')
                    need(record['valid'] and pair_value(record['original'], record['intervention']) == record['value'], 'paired utility differs')
                    original, intervention = record['original']['result'], record['intervention']['result']
                    need(record['outcome'] == str(int(original['success']))+str(int(intervention['success'])), 'paired outcome differs')
                    if stage['active']:
                        need(diagnosis is not None, 'active branch lacks a prediction model')
                        expected = diagnosis.choose(remaining)
                        expected.update(acquisition='active', remaining_step_ceiling=remaining)
                        need(decision == expected and decision['selected']['experiment'] == record['operator'], 'active selection reconstruction differs')
                    remaining -= original['env_steps']+intervention['env_steps']
                    if diagnosis is not None:
                        update = diagnosis.observe(record['operator'], record['outcome'],
                            pair_cluster=f'p{program}-pair{pair_index}',
                            attempt_ids=[original['id'], intervention['id']], evidence_sha256=digest(record))
                        stop = diagnosis.stopping(**manifest['stopping'])
                        need(bound(folder/'posterior.json') == {'update': update, 'stopping': stop}, 'posterior or stopping reconstruction differs')
                        available = len(stage['pairs'])-position-1
                        row = {'branch': branch, 'stage': stage_index, 'program': program, 'pair': pair_index,
                            'outcome': record['outcome'], 'operator': record['operator'],
                            'expected_information_gain': decision['selected'].get('expected_information_gain'),
                            'entropy_change': entropy(update['posterior_before'])-entropy(update['posterior_after']),
                            'predictive_probability': update['predictive_probability'],
                            'max_conditional_posterior': max(update['posterior_after'].values()),
                            'stop': stop['stop'], 'scheduled_pairs_remaining_at_stop': available if stop['stop'] else None}
                        active_rows.append(row)
                        observations.append(row)
                        need(not stop['stop'] or available == 0, 'this full-schedule diagnostic encountered an early-stop branch')
        need(visited == set(records), 'unaccounted search evidence')
        original_score = selection['scores']['original']
        selected_score = selection['scores'][selection['selected']]
        comparison = next(r for r in final['paired_comparisons'] if r['reference'] == 'original' and r['candidate'] == branch)
        rows = list(records.values())
        branches.append({'branch': branch, 'search_pairs': len(rows),
            'search_outcomes': dict(Counter(r['outcome'] for r in rows)),
            'search_positive_utility_pairs': sum(r['value'] > 0 for r in rows),
            'search_utility_gain_sum': sum(r['value'] for r in rows),
            'search_acquisition_modes': dict(Counter(r['acquisition'] for r in rows)),
            'active_observations_reconstructed': len(active_rows),
            'stop_flags': sum(r['stop'] for r in active_rows),
            'scheduled_pairs_remaining_at_any_stop': sum(r['scheduled_pairs_remaining_at_stop'] or 0 for r in active_rows),
            'selected': selection['selected'], 'selection_cases': original_score['episodes'],
            'original_selection_successes': original_score['successes'], 'selected_selection_successes': selected_score['successes'],
            'selection_utility_difference': selected_score['utility']-original_score['utility'],
            'evaluation_cases': comparison['episodes'], 'evaluation_repairs': comparison['repairs'],
            'evaluation_regressions': comparison['regressions'], 'evaluation_successes': final['arms'][branch]['successes']})
    return {'schema': 'diagnosis-learning-stages-analysis-v1', 'input_file_sha256': inputs,
        'implementation_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
            (Path(__file__).resolve(), ROOT/'repro/program_learning/active.py', ROOT/'repro/diagnosis_operator/learning.py')},
        'branches': branches, 'conditional_diagnosis_observations': observations,
        'stopping_rule': manifest['stopping'], 'schedule': manifest['schedule'],
        'new_physical_attempts': 0, 'new_model_requests': 0,
        'notes': [
            'Exploratory post-hoc analysis of the already completed study; no candidate, schedule, selection or held-out outcome is changed.',
            'Each branch has twelve paired search observations; corresponding branches reuse scene conditions and are not independent statistical samples.',
            'A and joint allow two pairs per program per stage, matching the minimum of two pairs required for stopping. Stack active stages allow only one pair and reset diagnosis each stage. Every observed stop therefore occurs at a stage endpoint and skips zero scheduled pairs.',
            'Expected information gain and posterior concentration are conditional on the supplied prediction model. Entropy reduction is not evidence that a physical cause was correctly identified.',
            'Joint has one more search repair than each other branch, but no additional final evaluation success. The analysis locates where observed gains disappear; it does not identify a unique causal explanation for transfer failure.',
            'This protocol evaluates experiment selection but does not demonstrate rollout savings from adaptive stopping. A future stopping test would need room beyond the minimum-pair threshold and a separately frozen budget comparison.',
        ]}


def markdown(result):
    lines = ['# Diagnosis learning: search, selection and transfer', '',
        '| Branch | Search repairs / pairs | Selection successes: original → selected | Final successes / cases | Final repairs / regressions | Stop flags / skipped scheduled pairs |',
        '|---|---:|---:|---:|---:|---:|']
    for row in result['branches']:
        lines.append(f"| {row['branch']} | {row['search_outcomes'].get('01', 0)}/{row['search_pairs']} | "
            f"{row['original_selection_successes']} → {row['selected_selection_successes']} / {row['selection_cases']} | "
            f"{row['evaluation_successes']}/{row['evaluation_cases']} | {row['evaluation_repairs']} / {row['evaluation_regressions']} | "
            f"{row['stop_flags']} / {row['scheduled_pairs_remaining_at_any_stop']} |")
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = ROOT/'runs/diagnosis-operator-factorial-v1-20261112'
    directory = ROOT/'results/diagnosis-operator-factorial-v1-20261112'
    result = analyze(out, directory/'final-audit.json', directory/'final-analysis.json')
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(markdown(result))
    print(json.dumps({'branches': len(result['branches']),
                      'diagnosis_observations_reconstructed': len(result['conditional_diagnosis_observations']),
                      'stop_flags': sum(r['stop_flags'] for r in result['branches']),
                      'skipped_pairs': sum(r['scheduled_pairs_remaining_at_any_stop'] for r in result['branches'])}))


if __name__ == '__main__':
    main()
