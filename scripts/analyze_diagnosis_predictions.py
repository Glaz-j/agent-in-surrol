"""Score recorded pre-observation predictions without new experiments or fitting."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new
from repro.program_learning.active import distribution
from scripts.analyze_diagnosis_learning_stages import analyze as reconstruct


def predictive(weights, likelihoods):
    distribution(weights)
    if set(weights) != set(likelihoods):
        raise ValueError('hypothesis coverage differs')
    outcomes = set(next(iter(likelihoods.values())))
    for values in likelihoods.values():
        distribution(values)
        if set(values) != outcomes:
            raise ValueError('outcome coverage differs')
    return distribution({y: sum(weights[h]*likelihoods[h][y] for h in weights)
                         for y in sorted(outcomes)})


def score(probabilities, outcome):
    distribution(probabilities)
    if outcome not in probabilities:
        raise ValueError('unregistered outcome')
    probability = probabilities[outcome]
    return {'observed_probability': probability,
            'negative_log_likelihood': -math.log(probability) if probability else None,
            'infinite_negative_log_likelihood': probability == 0,
            'brier_sum': sum((p-int(y == outcome))**2 for y, p in probabilities.items())}


def aggregate(rows):
    result = {'observations': len(rows), 'scores': {}}
    for method in ('updated', 'stage_prior', 'uniform'):
        values = [row['scores'][method] for row in rows]
        infinite = sum(v['infinite_negative_log_likelihood'] for v in values)
        result['scores'][method] = {
            'mean_negative_log_likelihood': None if infinite else
                sum(v['negative_log_likelihood'] for v in values)/len(values),
            'infinite_negative_log_likelihood_count': infinite,
            'mean_brier_sum': sum(v['brier_sum'] for v in values)/len(values)}
    return result


def analyze():
    out = ROOT/'runs/diagnosis-operator-factorial-v1-20261112'
    reports = ROOT/'results/diagnosis-operator-factorial-v1-20261112'
    stage_path = reports/'learning-stage-analysis-001.json'
    stage_analysis = read(stage_path)
    # Reconstruct decisions and posterior updates from the paid paired evidence,
    # then compare the complete object to the previously published analysis.
    current = reconstruct(out, reports/'final-audit.json', reports/'final-analysis.json')
    if current != stage_analysis:
        raise ValueError('published learning-stage reconstruction differs')
    inputs = dict(stage_analysis['input_file_sha256'])
    inputs[stage_path.relative_to(ROOT).as_posix()] = sha(stage_path)
    for name, expected in inputs.items():
        if sha(ROOT/name) != expected:
            raise ValueError('analysis input drift: '+name)
    rows, groups, positions = [], defaultdict(list), defaultdict(int)
    for observation in stage_analysis['conditional_diagnosis_observations']:
        branch, stage, program, pair = (observation[k] for k in ('branch', 'stage', 'program', 'pair'))
        stage_rel = f'learning/{branch}/stage{stage}.json'
        posterior_rel = f'acquisition/{branch}/stage{stage}/p{program}/pair{pair}/posterior.json'
        for rel in (stage_rel, posterior_rel):
            if (out/rel).relative_to(ROOT).as_posix() not in inputs:
                raise ValueError('prediction input absent from audited reconstruction')
        model = read(out/stage_rel)['prediction_model'][f'p{program}']
        update = read(out/posterior_rel)['update']
        likelihoods = model['experiments'][observation['operator']]['likelihoods']
        # Only the posterior BEFORE this outcome may predict this outcome.
        predictions = {'updated': predictive(update['posterior_before'], likelihoods),
                       'stage_prior': predictive(model['prior'], likelihoods)}
        predictions['uniform'] = {y: 1/len(predictions['updated']) for y in predictions['updated']}
        outcome = observation['outcome']
        if not math.isclose(predictions['updated'][outcome], observation['predictive_probability'],
                            rel_tol=0, abs_tol=1e-12):
            raise ValueError('recorded pre-observation probability differs')
        key = (branch, stage, program)
        position = positions[key]
        positions[key] += 1
        if position == 0 and predictions['updated'] != predictions['stage_prior']:
            raise ValueError('first observation already uses an updated prior')
        row = {k: observation[k] for k in ('branch', 'stage', 'program', 'pair', 'operator', 'outcome')}
        row.update(position_within_stage=position,
                   prediction_model_sha256=update['prediction_model_sha256'],
                   predictions=predictions,
                   scores={name: score(p, outcome) for name, p in predictions.items()})
        rows.append(row)
        groups[(branch, 'all')].append(row)
        groups[(branch, 'first' if position == 0 else 'later')].append(row)
    if len(rows) != 30:
        raise ValueError('expected all thirty audited diagnosis observations')
    return {'schema': 'diagnosis-predictive-scores-v1', 'input_file_sha256': inputs,
        'implementation_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
            (Path(__file__).resolve(), ROOT/'scripts/analyze_diagnosis_learning_stages.py',
             ROOT/'repro/program_learning/active.py')},
        'observations': rows, 'overall': aggregate(rows),
        'groups': [{'branch': key[0], 'position': key[1], **aggregate(value)}
                   for key, value in sorted(groups.items())],
        'new_physical_attempts': 0, 'new_model_requests': 0,
        'notes': [
            'Exploratory scoring of previously recorded development predictions; no refitting, candidate changes or new executions.',
            'Updated uses the recorded posterior before each observation; stage_prior reuses the original prior of that stage and program with the same likelihoods and actually selected experiment.',
            'Stage-prior scoring is an offline prediction comparator on the chosen experiments, not a replay of a different experiment-selection policy.',
            'Negative log likelihood uses natural logarithms; Brier is the sum of squared errors across four paired outcomes (00, 01, 10, 11). Lower is better for both.',
            'Uniform predicts one quarter for each paired outcome; it is a reference distribution, not a robot controller or repair baseline.',
            'First observations cannot benefit from within-stage posterior updating; stack resets after its single active pair, leaving no later observations.',
            'Chosen experiments are adaptive, branches share scenes, and each group is small. These descriptive proper scores do not establish calibration, causal attribution accuracy, or significance.',
            'No ground-truth physical cause labels are available here. Even better outcome predictions would not establish correct identification of a physical failure cause.',
        ]}


def markdown(result):
    lines = ['# Diagnosis: pre-observation outcome prediction scores', '',
             '| Branch | Within-stage position | Observations | Updated NLL | Stage-prior NLL | Uniform NLL | Updated Brier | Stage-prior Brier |',
             '|---|---|---:|---:|---:|---:|---:|---:|']
    def value(x):
        return 'infinite' if x is None else f'{x:.4f}'
    for group in result['groups']:
        s = group['scores']
        cells = [group['branch'], group['position'], str(group['observations'])]
        cells += [value(s[k]['mean_negative_log_likelihood']) for k in ('updated', 'stage_prior', 'uniform')]
        cells += [value(s[k]['mean_brier_sum']) for k in ('updated', 'stage_prior')]
        lines.append('| '+' | '.join(cells)+' |')
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze()
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(markdown(result))
    print(json.dumps({'observations': len(result['observations']),
                      'verified_input_files': len(result['input_file_sha256']),
                      'overall': result['overall']}))


if __name__ == '__main__':
    main()
