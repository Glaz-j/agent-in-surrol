"""Interpret measured acquisition coverage without treating development as transfer."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, write_new, sha, verify_seal
from scripts.report_monitor_factorial import need
from scripts.analyze_skill_group_continual import paired, costs


def execution_costs(rows):
    rows = list(rows)
    return {'episodes': len(rows), 'successes': sum(r['success'] for r in rows),
            **{key: {'known_sum': sum(r[key] for r in rows if r[key] is not None),
                     'unknown_episodes': sum(r[key] is None for r in rows)} for key in ('steps', 'queries')}}


def analyze(out, audit_path):
    audit = read(audit_path); m = verify_seal(read(out/'manifest.json')); result = read(out/'results.json')
    need(audit['audit_valid'], 'full acquisition audit required')
    need(audit['manifest_sha256'] == m['sha256'] and audit['results_sha256'] == sha(out/'results.json'), 'audited results differ')
    need(audit['auditor_sha256'] == sha(ROOT/'scripts/report_skill_probe_coverage.py'), 'acquisition auditor drift')
    need(audit['execution_auditor_sha256'] == sha(ROOT/'scripts/audit_skill_probe_coverage_snapshot.py'), 'execution auditor drift')
    need(audit['scores'] == result['scores'], 'audited summaries differ')
    arms = {}; matrices = {}
    for label in m['arms']:
        record_path = 'learning/'+label+'/record.json'
        need(audit['learning_artifact_sha256'][record_path] == sha(out/record_path), 'audited acquisition record drift')
        record = read(out/record_path)
        if record['status'] != 'valid_candidate':
            arms[label] = {'status': record['status']}; continue
        samples_path = record['samples_path']
        need(audit['learning_artifact_sha256'][samples_path] == sha(out/samples_path), 'audited samples drift')
        samples = read(out/samples_path)
        arms[label] = {**result['scores'][label], 'body_application_fraction': sum(s['body_attempts'] > 0 for s in samples)/len(samples) if samples else None,
            'learned_execution_costs': execution_costs(r for r in audit['execution']['episode_rows'] if r['path'].startswith('development/'+label+'/learned/')),
            'fixed_execution_costs': {v['id']: execution_costs(r for r in audit['execution']['episode_rows']
                if r['path'].startswith('development/'+label+'/fixed-'+v['id']+'/')) for v in record['candidate']['versions']},
            'body_returns': sum(s['body_returns'] for s in samples),
            'single_group_success_repairs': sum(not s['reference_success'] and s['candidate_success'] for s in samples),
            'single_group_success_regressions': sum(s['reference_success'] and not s['candidate_success'] for s in samples),
            'unique_scene_clusters': len({s['cluster'] for s in samples}),
            'repaired_control_cases': sorted({s['control_result_path'] for s in samples
                                             if not s['reference_success'] and s['candidate_success']}),
            'regressed_control_cases': sorted({s['control_result_path'] for s in samples
                                              if s['reference_success'] and not s['candidate_success']}),
            'per_scene_cluster': {cluster: {'samples': sum(s['cluster'] == cluster for s in samples),
                'samples_with_body': sum(s['cluster'] == cluster and s['body_attempts'] > 0 for s in samples),
                'success_repairs': sum(s['cluster'] == cluster and not s['reference_success'] and s['candidate_success'] for s in samples)}
                for cluster in sorted({s['cluster'] for s in samples})},
            'application_by_version': {v['id']: {'samples': sum(s['version'] == v['id'] for s in samples),
                'samples_with_body': sum(s['version'] == v['id'] and s['body_attempts'] > 0 for s in samples)} for v in record['candidate']['versions']}}
        matrices[label] = record['learned']
    comparison = None
    if set(matrices) == set(m['arms']):
        ids = [c['id'] for c in m['cases']]
        comparison = paired(matrices['temporal'], matrices['guard_feasible'], ids)
        comparison['by_program'] = {str(program): paired(matrices['temporal'], matrices['guard_feasible'],
            [c['id'] for c in m['cases'] if c['program'] == program]) for program in sorted({c['program'] for c in m['cases']})}
        comparison['scope'] = 'learned full programs on exposed development cases; no held-out generalization claim'
    return {'schema': 'skill-probe-coverage-analysis-v1', 'audit_sha256': sha(audit_path), 'analysis_sha256': sha(__file__),
        'arms': arms, 'paired_learned_comparison': comparison, 'campaign_costs': costs(result['budget']['attempts']),
        'original_execution_costs': execution_costs(r for r in audit['execution']['episode_rows'] if r['path'].startswith('development/original/')),
        'notes': ['Both acquisition rules have the same two-probes-per-scene/version ceiling. Excluding structurally impossible sites may reduce consumed trials; report actual counts alongside the common ceiling.',
                  'More applied bodies are a diagnostic result, not automatically better robot behavior. Completion, regressions and full execution costs are measured separately.',
                  'The twelve cases were exposed development cases before this diagnostic. Repeated probes and two conditions share scene clusters; do not count them as independent transfer trials.',
                  'No new model calls occur in this diagnostic. The same historical Astra candidate and its earlier acquisition costs are shared; no cost-free generation claim.',
                  'The original factorial remains unchanged. A revised continual protocol starts fresh libraries and does not import these candidate outcomes.']}


def markdown(result):
    lines = ['# Actual skill-body coverage under matched acquisition ceilings', '',
             '| Acquisition | Paired samples | Samples with executed body | Single-group repairs / regressions | Learned completion | Native validation attempts |',
             '|---|---:|---:|---:|---:|---:|']
    for label, r in result['arms'].items():
        if r['status'] != 'valid_candidate':
            lines.append(f"| {label} | {r['status']} | — | — | — | — |")
        else:
            score = r['learned_score']
            lines.append(f"| {label} | {r['paired_samples']} | {r['samples_with_body']} | {r['single_group_success_repairs']} / {r['single_group_success_regressions']} | {score['successes']}/{score['episodes']} | {r['native_validation_attempts']} |")
    lines += ['', '| Execution | Successes | Physical steps | State queries |', '|---|---:|---:|---:|']
    rows = {'original': result['original_execution_costs']}
    for label, arm in result['arms'].items():
        if arm['status'] == 'valid_candidate':
            rows[label+'/learned'] = arm['learned_execution_costs']
            rows.update({label+'/fixed/'+version: r for version, r in arm['fixed_execution_costs'].items()})
    for label, r in rows.items():
        lines.append(f"| {label} | {r['successes']}/{r['episodes']} | {r['steps']['known_sum']} | {r['queries']['known_sum']} |")
    lines += ['', *['- '+note for note in result['notes']]]
    return '\n'.join(lines)+'\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path); parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); result = analyze(args.root.resolve(), args.audit.resolve())
    write_new(args.out, result)
    with args.out.with_suffix('.md').open('x', encoding='utf-8', newline='\n') as handle: handle.write(markdown(result))
    print(json.dumps({'arms': result['arms'], 'paired_learned_comparison': result['paired_learned_comparison']}))


if __name__ == '__main__': main()
