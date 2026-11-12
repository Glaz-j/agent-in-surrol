"""Sum explicitly selected learning ledgers without treating unknown costs as zero.

This verifies ledger integrity, not native execution or learning semantics. Use
the separate study audits for those claims. Historical inputs are not charged
again merely because another study references them.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new

FIELDS = {
    'rollout': ('env_steps', 'public_state_queries', 'episode_wall_s_including_model_wait'),
    'model_call': ('tokens', 'wall_s', 'http_attempts'),
}
STATUSES = {'completed', 'task_failure', 'invalid_proposal', 'provider_error',
            'timeout', 'runtime_error', 'unknown'}
LEGACY_OWNERS = {'operator-learning-pilot-v1': 'operator_learning',
                 'monitor-learning-pilot-v1': 'monitor_learning'}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def totals(rows):
    result = {}
    for kind, expected in FIELDS.items():
        selected = [r for r in rows if r['kind'] == kind]
        keys = sorted(set(expected) | {k for r in selected for k in r['costs']})
        result[kind] = {
            'reserved_attempts': len(selected),
            'settled_attempts': sum(r['receipt_path'] is not None for r in selected),
            'pending_attempts': sum(r['receipt_path'] is None for r in selected),
            'dispositions': dict(Counter(r['status'] for r in selected)),
            'costs': {key: {
                'known_sum': sum(r['costs'][key] for r in selected if r['costs'].get(key) is not None),
                'known_attempts': sum(r['costs'].get(key) is not None for r in selected),
                'unknown_attempts': sum(r['costs'].get(key) is None for r in selected),
            } for key in keys},
        }
    return result


def collect(studies, *, root=ROOT):
    root = root.resolve()
    paths = [Path(p).resolve() for p in studies]
    need(paths and len(paths) == len(set(paths)), 'explicit nonempty unique study paths required')
    need(all(p.parent == root/'runs' for p in paths), 'studies must be direct run directories in this repository')
    started = timestamp()
    rows, study_rows = [], []
    for study in paths:
        label = study.relative_to(root).as_posix()
        manifest = verify_seal(read(study/'manifest.json'))
        folder = study/'budget'
        config = verify_seal(read(folder/'budget.json'))
        need(config.get('schema') == 'program-learning-budget-v1', 'unsupported budget schema')
        limits, owner = config['limits'], config['owner']
        need(isinstance(owner, str) and owner and set(limits) == set(FIELDS), 'invalid ledger owner or kinds')
        need(all(type(v) is int and v >= 0 for v in limits.values()), 'invalid limits')
        legacy_owner = LEGACY_OWNERS.get(manifest.get('schema'))
        expected_limits = ({'rollout': manifest['max_rollouts'], 'model_call': manifest['model_calls']}
                           if legacy_owner else manifest.get('limits'))
        expected_owner = legacy_owner or manifest.get('budget_owner')
        need(expected_limits == limits and expected_owner == owner,
             'ledger differs from frozen manifest budget')
        selected = []
        claim_paths = sorted(folder.glob('*.claim.json'))
        for path in claim_paths:
            claim = verify_seal(read(path))
            kind, slot = claim['kind'], claim['slot']
            need(kind in limits and type(slot) is int and 0 <= slot < limits[kind], 'claim exceeds declared limit')
            identifier = f'{kind}-{slot:04d}'
            need(claim['id'] == identifier and path.name == identifier+'.claim.json', 'noncanonical claim identity')
            need(claim['owner'] == owner and claim['budget_sha256'] == config['sha256'], 'foreign budget claim')
            need(re.fullmatch('[0-9a-f]{64}', claim['proposal_sha256']) is not None, 'invalid proposal digest')
            receipt_path = folder/(identifier+'.receipt.json')
            receipt = verify_seal(read(receipt_path)) if receipt_path.exists() else None
            if receipt is not None:
                need(receipt['claim_sha256'] == claim['sha256'], 'receipt claim mismatch')
                need(receipt['status'] in STATUSES, 'unknown receipt disposition')
                need(re.fullmatch('[0-9a-f]{64}', receipt['evidence_sha256']) is not None, 'invalid evidence digest')
                need(isinstance(receipt['costs'], dict), 'invalid cost record')
                need(all(v is None or (type(v) in (int, float) and math.isfinite(v) and v >= 0)
                         for v in receipt['costs'].values()), 'invalid numeric cost')
            selected.append({
                'study': label, 'kind': kind, 'slot': slot,
                'claim_path': path.relative_to(root).as_posix(), 'claim_file_sha256': sha(path),
                'receipt_path': receipt_path.relative_to(root).as_posix() if receipt else None,
                'receipt_file_sha256': sha(receipt_path) if receipt else None,
                'evidence_sha256': receipt['evidence_sha256'] if receipt else None,
                'status': receipt['status'] if receipt else 'pending',
                'costs': receipt['costs'] if receipt else {},
            })
        for path in folder.glob('*.receipt.json'):
            need(path.with_name(path.name.replace('.receipt.json', '.claim.json')).is_file(), 'orphan receipt')
        for kind in limits:
            slots = sorted(r['slot'] for r in selected if r['kind'] == kind)
            need(slots == list(range(len(slots))), 'missing or repeated budget slot')
        study_rows.append({
            'study': label, 'manifest_sha256': manifest['sha256'], 'manifest_file_sha256': sha(study/'manifest.json'),
            'budget_file_sha256': sha(folder/'budget.json'), 'owner': owner, 'limits': limits,
            'summary': totals(selected),
        })
        rows.extend(selected)
    return {
        'schema': 'program-learning-budget-inventory-v1', 'ledger_integrity_verified': True,
        'snapshot_started_utc': started, 'snapshot_finished_utc': timestamp(),
        'implementation_sha256': {p.relative_to(ROOT).as_posix(): sha(p) for p in
                                  (Path(__file__).resolve(), ROOT/'repro/program_learning/artifacts.py')},
        'selected_studies': study_rows, 'summary': totals(rows), 'attempts': rows,
        'notes': [
            'Scope is exactly the explicitly selected run directories. This is not an automatic whole-project cost total.',
            'Each physical ledger reservation is counted once by study path and claim ID. Identical-content reruns in different directories remain distinct paid attempts.',
            'Pending claims are reserved slots, not verified completed executions. Their unreported costs remain unknown.',
            'Costs and disposition labels come from integrity-checked receipts. Native evidence, model usage and learning decisions require the separate study auditors.',
            'Historical source generation, prior candidate libraries and prerequisite studies are outside the total unless their own ledgers are explicitly selected. References alone never create duplicate charges.',
            'A live inventory reads studies sequentially and is not an atomic campaign-wide cutoff or proof of terminal completion.',
            'Known sums are partial when unknown counts are nonzero. Duration sums measure resource occupancy, not elapsed campaign time. No currency conversion or equal per-arm cost allocation is inferred.',
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', action='append', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = collect(args.study)
    write_new(args.out, report)
    print(json.dumps({'studies': len(report['selected_studies']), 'summary': report['summary']}))


if __name__ == '__main__':
    main()
