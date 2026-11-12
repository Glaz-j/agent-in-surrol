"""Paired forward/backward effects, arrival-order controls and complete costs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from scripts.report_monitor_factorial import need


def success(row):
    return bool(row['valid'] and row.get('result') and row['result']['success'])


def paired(reference, candidate, ids):
    ids = list(ids)
    need(set(ids) <= set(reference) & set(candidate), 'paired case coverage differs')
    result = {'episodes': len(ids), 'reference_successes': sum(success(reference[k]) for k in ids),
              'candidate_successes': sum(success(candidate[k]) for k in ids),
              'repairs': sum(not success(reference[k]) and success(candidate[k]) for k in ids),
              'regressions': sum(success(reference[k]) and not success(candidate[k]) for k in ids)}
    for field in ('env_steps', 'public_state_queries'):
        def total(rows):
            values = [rows[k].get('result', {}).get(field) if rows[k].get('result') else None for k in ids]
            return sum(values) if all(type(v) in (int, float) for v in values) else None
        before, after = total(reference), total(candidate)
        result[field] = {'reference': before, 'candidate': after,
                         'difference': after-before if before is not None and after is not None else None}
    result['unknown_or_invalid_cases'] = sum(not reference[k]['valid'] or not candidate[k]['valid'] for k in ids)
    return result


def partition(cases, order, stage):
    seen = {i for batch in order[:stage+1] for i in batch}
    new = set(order[stage]); all_psm = {i for batch in order for i in batch}
    groups = {'old': seen-new, 'new': new, 'future': all_psm-seen,
              'camera_fallback': {c['program'] for c in cases}-all_psm}
    return {name: [c['id'] for c in cases if c['program'] in programs] for name, programs in groups.items()}


def costs(entries):
    result = {}
    for kind in ('rollout', 'model_call'):
        selected = [e['receipt'] for e in entries if e['claim']['kind'] == kind]
        need(all(r is not None for r in selected), 'unsettled cost in final analysis')
        keys = sorted({key for receipt in selected for key in receipt['costs']})
        result[kind] = {'attempts': len(selected), 'dispositions': dict(Counter(r['status'] for r in selected)),
            'costs': {key: {'known_sum': sum(r['costs'][key] for r in selected if r['costs'].get(key) is not None),
                            'unknown_attempts': sum(r['costs'].get(key) is None for r in selected)} for key in keys}}
    return result


def analyze(out, audit_path):
    audit = read(audit_path); m = verify_seal(read(out/'manifest.json'))
    need(audit['audit_valid'] and audit['continual_complete'], 'complete continual audit required')
    need(audit['manifest_sha256'] == m['sha256'] and audit['results_sha256'] == sha(out/'results.json'), 'audited result drift')
    auditors = {'skill-group-continual-v1': 'scripts/report_skill_group_continual.py',
                'skill-group-continual-v2': 'scripts/report_skill_group_continual_v2.py',
                'skill-group-continual-v4': 'scripts/report_skill_group_continual_v4.py'}
    need(m['schema'] in auditors, 'unsupported continual study schema')
    auditor = auditors[m['schema']]
    need(audit['auditor_sha256'] == sha(ROOT/auditor), 'continual auditor drift')
    def matrix(label):
        path = 'matrices/evaluation/'+label+'.json'
        need(audit['matrix_sha256'][path] == sha(out/path), 'audited matrix drift')
        return read(out/path)
    cases = [c for c in m['cases'] if c['split'] == 'evaluation']
    ids = [c['id'] for c in cases]
    original = matrix('original')
    need(set(original) == set(ids), 'original evaluation coverage differs')
    matrices = {f'order{o}/{b}/stage{s}': matrix(f'order{o}/{b}/stage{s}')
                for o in range(len(m['orders'])) for b in m['branches'] for s in range(len(m['orders'][o]))}
    need(all(set(rows) == set(ids) for rows in matrices.values()), 'checkpoint evaluation coverage differs')
    checkpoints, retention, controls, stage_costs = [], [], [], []
    previous_consumed = {'rollout': len([c for c in m['cases'] if c['split'] == 'development']), 'model_call': 0}
    all_costs = read(out/'results.json')['budget']['attempts']
    shared_original = [e for e in all_costs if e['claim']['kind'] == 'rollout' and e['claim']['slot'] < previous_consumed['rollout']]
    previous_claims = {e['claim']['sha256'] for e in shared_original}
    for o, order in enumerate(m['orders']):
        arrival = {program: stage for stage, batch in enumerate(order) for program in batch}
        for branch in m['branches']:
            for stage in range(len(order)):
                label = f'order{o}/{branch}/stage{stage}'; current = matrices[label]
                previous = original if stage == 0 else matrices[f'order{o}/{branch}/stage{stage-1}']
                groups = partition(cases, order, stage)
                checkpoints.append({'label': label, 'order': o, 'branch': branch, 'stage': stage,
                    'from_original': paired(original, current, ids), 'from_previous_checkpoint': paired(previous, current, ids),
                    'groups': {group: {'from_original': paired(original, current, keys),
                                      'from_previous_checkpoint': paired(previous, current, keys)} for group, keys in groups.items()},
                    'conditions': {condition: paired(original, current, [c['id'] for c in cases if c['condition_group'] == condition])
                                   for condition in sorted({c['condition_group'] for c in cases})}})
                for program, first in arrival.items():
                    if first >= stage: continue
                    baseline = matrices[f'order{o}/{branch}/stage{first}']
                    keys = [c['id'] for c in cases if c['program'] == program]
                    retention.append({'order': o, 'branch': branch, 'stage': stage, 'program': program,
                                      'arrival_stage': first, **paired(baseline, current, keys)})
                path = 'stages/'+label+'/checkpoint.json'
                need(audit['checkpoint_sha256'][path] == sha(out/path), 'audited stage checkpoint drift')
                checkpoint = read(out/path)
                consumed = checkpoint['budget']['consumed']
                delta = {key: consumed[key]-previous_consumed[key] for key in consumed}
                need(all(v >= 0 for v in delta.values()), 'nonmonotone chronological cost')
                stage_costs.append({'label': label, 'new_paid_attempts': delta, 'accepted': checkpoint['result']['accepted'],
                                    'costs': costs([e for e in checkpoint['budget']['attempts'] if e['claim']['sha256'] not in previous_claims]),
                                    'active_versions': len(checkpoint['result']['plan']['candidate']['versions']) if checkpoint['result']['plan']['candidate'] else 0})
                previous_consumed = consumed
                previous_claims = {e['claim']['sha256'] for e in checkpoint['budget']['attempts']}
        for stage in range(len(order)):
            for reference in ('fixed', 'single'):
                controls.append({'order': o, 'stage': stage, 'reference': reference, 'candidate': 'joint',
                    **paired(matrices[f'order{o}/{reference}/stage{stage}'], matrices[f'order{o}/joint/stage{stage}'], ids)})
    execution = audit['execution']; model_rows = execution['model_results']
    model_costs = {'requests': len(model_rows), 'known_tokens': sum(r['tokens']['total_tokens'] for r in model_rows if r['tokens']),
                   'unknown_token_attempts': sum(r['tokens'] is None for r in model_rows)}
    return {'schema': 'skill-group-continual-analysis-v1', 'audit_sha256': sha(audit_path), 'analysis_sha256': sha(__file__),
        'checkpoints': checkpoints, 'backward_effects_since_arrival': retention, 'paired_structure_version_controls': controls,
        'stage_costs': stage_costs, 'model_costs': model_costs,
        'all_campaign_costs': costs(all_costs), 'shared_original_development_costs': costs(shared_original),
        'final_evaluation_costs': costs([e for e in all_costs if e['claim']['sha256'] not in previous_claims]),
        'physical_attempts': execution['physical_attempts_verified'], 'invalid_executions': execution['invalid_executions'],
        'notes': ['Each checkpoint has 100 clean and 60 strong cases. Future-task effects compare to the same original programs; backward effects compare to the checkpoint immediately after each task batch arrived.',
                  'Twenty-seven checkpoints and three cyclic orders share task programs and scene seeds. Their cases are paired/correlated, not independent samples for a pooled significance claim.',
                  'Stage costs include rejected models and all development/calibration trials; shared original development and all final evaluation executions are included in campaign totals, not double charged to stages.',
                  'Durations are summed per-attempt resource time, not campaign elapsed time; parallel native runs overlap. Unknown costs retain explicit counts.',
                  'Camera programs use explicit original fallback. Results establish only this simulator, task bank and three batch orders. Historical generation costs remain separate.']}


def markdown(result):
    lines = ['# Sequential native skill learning', '',
             '| Order | Method | Stage | Completion | Old-task regressions vs previous | Future-task repairs vs original |',
             '|---|---|---:|---:|---:|---:|']
    for r in result['checkpoints']:
        total = r['from_original']; old = r['groups']['old']['from_previous_checkpoint']; future = r['groups']['future']['from_original']
        lines.append(f"| {r['order']} | {r['branch']} | {r['stage']} | {total['candidate_successes']}/{total['episodes']} | {old['regressions']} | {future['repairs']} |")
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path); parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as handle: handle.write(markdown(result))
    print(json.dumps({'physical_attempts': result['physical_attempts'], 'model_costs': result['model_costs']}))


if __name__ == '__main__': main()
