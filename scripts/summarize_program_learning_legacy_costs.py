"""Account for the three early studies with split budgets or no budget ledger.

These fixed historical layouts are kept separate from the standard inventory.
No historical manifest, claim, execution or model response is rewritten.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new
from repro.program_learning.budget import BudgetLedger
from scripts.summarize_program_learning_budgets import need, totals


def historical_ledger(folder, limits, owner, expected):
    summary = BudgetLedger(folder, limits, owner=owner).summary()
    need(summary == expected, 'historical ledger differs from audited results')
    need(summary['unsettled'] == 0, 'unsettled historical claim')
    return summary


def build():
    references, inputs, attempts, parity = [], {}, [], []

    def bind(path):
        relative = path.relative_to(ROOT).as_posix()
        value = sha(path)
        need(inputs.setdefault(relative, value) == value, 'input changed during accounting')
        return relative

    def study(name, auditor, results=None):
        out = ROOT/'runs'/name
        manifest = verify_seal(read(out/'manifest.json'))
        path = ROOT/'results'/name/'final-audit.json'
        audit = read(path)
        need(audit['complete_valid'] is True and not audit['errors'], 'complete historical audit required')
        need(audit['manifest_sha256'] == manifest['sha256'], 'historical manifest drift')
        need(audit.get('auditor_sha256', audit.get('reporter_sha256')) == sha(ROOT/'scripts'/auditor),
             'historical auditor drift')
        bind(out/'manifest.json'); bind(path); bind(ROOT/'scripts'/auditor)
        if results:
            need(audit['results_sha256'] == sha(out/results), 'historical results drift')
            bind(out/results)
        references.append({'study': out.relative_to(ROOT).as_posix(), 'audit': path.relative_to(ROOT).as_posix(),
                           'manifest_sha256': manifest['sha256'], 'audit_sha256': sha(path)})
        return out, manifest, audit

    def ledger(out, directory, limits, owner, expected):
        folder = out/directory
        summary = historical_ledger(folder, limits, owner, expected)
        bind(folder/'budget.json')
        rows = []
        for entry in summary['attempts']:
            claim, receipt = entry['claim'], entry['receipt']
            kind, slot = claim['kind'], claim['slot']
            need(kind in limits and type(slot) is int and 0 <= slot < limits[kind], 'historical slot outside budget')
            need(claim['id'] == f'{kind}-{slot:04d}' and claim['owner'] == owner, 'historical claim identity differs')
            cp = folder/(claim['id']+'.claim.json'); rp = folder/(claim['id']+'.receipt.json')
            rows.append({'study': out.relative_to(ROOT).as_posix(), 'kind': kind, 'slot': slot,
                'claim_path': bind(cp), 'receipt_path': bind(rp), 'status': receipt['status'],
                'evidence_sha256': receipt['evidence_sha256'], 'costs': receipt['costs']})
        for kind in limits:
            slots = sorted(r['slot'] for r in rows if r['kind'] == kind)
            need(slots == list(range(len(slots))), 'historical budget has missing slots')
        attempts.extend(rows)
        return rows

    out, manifest, audit = study('program-learning-diagnosis-pilot-v1-20261112',
                                'report_program_learning_diagnosis_pilot.py', 'pilot-results.json')
    need(manifest['arms'] == ['active', 'random'], 'unexpected historical pilot arms')
    pilot_results = read(out/'pilot-results.json')
    diagnostic = ledger(out, 'shared-proposal-budget', {'model_call': manifest['model_calls'], 'rollout': 0},
                        'shared_proposals', pilot_results['shared_model_cost'])
    for arm in manifest['arms']:
        diagnostic += ledger(out, arm+'-budget', {'model_call': 0, 'rollout': manifest['rollouts_per_arm']},
                             arm, pilot_results['arm_costs'][arm])
    summary = totals(diagnostic)
    need(summary['rollout']['settled_attempts'] == audit['actual_rollouts'], 'diagnosis rollout count differs')
    need(summary['model_call']['settled_attempts'] == audit['actual_model_attempts'], 'diagnosis request count differs')
    need(summary['model_call']['costs']['tokens']['known_sum'] == audit['known_tokens'] and
         summary['model_call']['costs']['tokens']['unknown_attempts'] == audit['unknown_token_attempts'], 'diagnosis usage differs')

    out, manifest, audit = study('program-learning-failure-validation-v1-20261112',
                                'report_program_learning_failure_validation.py', 'results.json')
    need(manifest['new_model_calls'] == audit['new_model_calls'] == 0, 'unexpected validation model use')
    validation = ledger(out, 'budget', {'model_call': 0, 'rollout': manifest['max_rollouts']},
                        'failure_validation', read(out/'results.json')['budget'])
    need(totals(validation)['rollout']['settled_attempts'] == audit['physical_attempts'], 'validation count differs')
    for key, expected in [('env_steps', audit['simulation_steps']), ('public_state_queries', audit['state_queries'])]:
        value = totals(validation)['rollout']['costs'][key]
        need(value['unknown_attempts'] == 0 and value['known_sum'] == expected, 'validation resource mismatch')

    out, manifest, audit = study('program-learning-preflight-v1-20261112', 'report_program_learning_preflight.py')
    need(manifest['model_calls'] == 0 and audit['audited'] == audit['planned'] == 40, 'complete zero-model parity required')
    for episode in audit['episodes']:
        path = ROOT/episode['result_path']
        need(path.parent.parent == out, 'foreign parity episode')
        need(sha(path) == episode['result_sha256'] and sha(path.parent/'process.json') == episode['process_sha256'], 'parity evidence drift')
        result = read(path)
        need(result['model_calls'] == result['model_tokens'] == 0, 'unexpected parity model cost')
        need(all(result[k] == episode[k] for k in ('env_steps', 'public_state_queries', 'success')), 'parity accounting differs')
        parity.append({'result_path': bind(path), 'process_path': bind(path.parent/'process.json'),
                       'env_steps': result['env_steps'], 'public_state_queries': result['public_state_queries']})
    need(len(parity) == len({r['result_path'] for r in parity}) == 40, 'duplicate or missing parity attempt')
    need(len(attempts) == len({r['claim_path'] for r in attempts}), 'double-charged historical reservation')
    combined = totals(attempts)
    return {'schema': 'program-learning-legacy-cost-supplement-v1',
        'implementation_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
            (Path(__file__).resolve(), ROOT/'scripts/summarize_program_learning_budgets.py',
             ROOT/'repro/program_learning/budget.py', ROOT/'repro/program_learning/artifacts.py')},
        'studies': references, 'input_file_sha256': inputs, 'ledger_attempts': attempts,
        'ledger_summary': combined, 'preledger_parity_executions': parity,
        'combined_counts': {'physical_attempts': combined['rollout']['settled_attempts']+len(parity),
                            'model_attempts': combined['model_call']['settled_attempts'],
                            'known_tokens': combined['model_call']['costs']['tokens']['known_sum'],
                            'unknown_token_attempts': combined['model_call']['costs']['tokens']['unknown_attempts']},
        'notes': ['Scope is exactly the three named historical studies; all remain separate from the standard-budget inventories.',
                  'The failure-validation study reuses the diagnosis proposals; those three requests are charged once in the shared proposal ledger.',
                  'Forty executor-parity executions predate the budget ledger. Their existing final audit and result/process digests bind their separate counts; no synthetic claims are created.',
                  'This reconstructs costs and checks agreement with existing semantic audits. It does not rerun those audits or establish new performance evidence.',
                  'Historical source construction and all other research directories are outside this supplement.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = build()
    write_new(args.out, result)
    print(json.dumps({'studies': len(result['studies']), 'bound_input_files': len(result['input_file_sha256']),
                      **result['combined_counts']}))


if __name__ == '__main__':
    main()
