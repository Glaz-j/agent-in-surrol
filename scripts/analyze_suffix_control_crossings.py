"""Complete-case controller-choice headroom; never a local causal effect label."""
import argparse
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from scripts.analyze_suffix_control_context import analyze as context_analysis, RUN, PROOF
from scripts.run_suffix_pair_controls import ARMS

VARIANTS = ('snapshot', 'inline')


def dominates_cost(a, b):
    """Only compare costs when both full tasks succeeded."""
    if not (a['qualified_success'] and b['qualified_success']):
        return False
    x, y = (a['steps'], a['queries']), (b['steps'], b['queries'])
    return all(i <= j for i, j in zip(x, y)) and any(i < j for i, j in zip(x, y))


def choice_headroom(rows, arms=ARMS):
    """Rows are one source pair and condition, with every controller/variant."""
    expected = {(a, v) for a in arms for v in VARIANTS}
    table = {}
    for row in rows:
        key = row['arm'], row['variant']
        if key in table or key not in expected:
            raise ValueError('duplicate or unexpected controller/variant slot')
        table[key] = row
    if set(table) != expected:
        raise ValueError('complete controller/variant matrix required')
    invalid = [list(k) for k, r in table.items()
               if not r['supported'] or not r.get('qualified', False)]
    if invalid:
        return {'comparison_valid': False, 'invalid_slots': invalid,
                'completion_crossings': None, 'cost_crossings': None,
                'oracle_extra_completions': None}
    for row in rows:
        if type(row['qualified_success']) is not bool:
            raise ValueError('explicit boolean completion required')
        if any(type(row[k]) is not int or row[k] < 0 for k in ('steps', 'queries')):
            raise ValueError('known nonnegative realized costs required')
    successful = {v: [a for a in arms if table[a, v]['qualified_success']] for v in VARIANTS}
    common = [a for a in arms if all(a in successful[v] for v in VARIANTS)]
    counts = {a: sum(table[a, v]['qualified_success'] for v in VARIANTS) for a in arms}
    best = max(counts.values())
    oracle = sum(bool(successful[v]) for v in VARIANTS)
    crossings, cost_crossings = [], []
    for a, b in itertools.combinations(arms, 2):
        signs = [int(table[a, v]['qualified_success']) - int(table[b, v]['qualified_success'])
                 for v in VARIANTS]
        if signs[0] * signs[1] == -1:
            crossings.append({'controllers': [a, b], 'snapshot_preferred': a if signs[0] > 0 else b,
                              'inline_preferred': a if signs[1] > 0 else b})
        # No weighting of steps against queries, no reward for failing faster.
        directions = [1 if dominates_cost(table[a, v], table[b, v]) else
                      -1 if dominates_cost(table[b, v], table[a, v]) else 0 for v in VARIANTS]
        if directions[0] * directions[1] == -1:
            cost_crossings.append({'controllers': [a, b],
                                  'snapshot_preferred': a if directions[0] > 0 else b,
                                  'inline_preferred': a if directions[1] > 0 else b})
    cost_frontiers = {v: [a for a in successful[v] if not any(
        dominates_cost(table[b, v], table[a, v]) for b in successful[v])] for v in VARIANTS}
    return {'comparison_valid': True, 'invalid_slots': [], 'successful_controllers': successful,
            'shared_successful_controllers': common, 'completion_crossings': crossings,
            'success_only_cost_frontiers': cost_frontiers, 'cost_crossings': cost_crossings,
            'completions_by_controller': counts, 'best_single_controller_completions': best,
            'best_single_controllers': [a for a in arms if counts[a] == best],
            'hindsight_oracle_completions': oracle, 'oracle_extra_completions': oracle-best}


def analyze():
    # This verifies complete audit binding, implementation, and every raw hash.
    context = context_analysis()
    proof = verify_seal(read(PROOF)); manifest = verify_seal(read(RUN/'manifest.json'))
    if not proof['comparison_valid']:
        raise ValueError('all 64 slots must qualify before reporting controller-choice headroom')
    cases = {c['id']: c for c in manifest['cases']}
    if len(proof['records']) != 64 or len({(r['arm'], r['case']) for r in proof['records']}) != 64:
        raise ValueError('complete unique 64-slot coverage required')
    records = []
    for pair in sorted({c['pair'] for c in manifest['cases']}):
        for condition in ('clean', 'fault'):
            selected = [r for r in proof['records'] if cases[r['case']]['pair'] == pair
                        and r['case'].endswith('-'+condition)]
            rows = [{**r, 'variant': cases[r['case']]['variant']} for r in selected]
            selected_keys = {(r['arm'], r['case']) for r in selected}
            invocations = [e for r in context['records'] if (r['arm'], r['case']) in selected_keys
                           for e in r['recoveries']]
            records.append({'pair': pair, 'condition': condition, **choice_headroom(rows),
                            'repair_invocations': len(invocations),
                            'repair_invocations_with_remaining_source_contrast': sum(
                                e['source_contrast_still_in_future'] for e in invocations),
                            'matched_boundary_causal_effect_established': False})
    return seal({'schema': 'suffix-whole-controller-choice-headroom-v1',
                 'script_sha256': sha(__file__), 'primary_audit_sha256': sha(PROOF),
                 'context_analysis_sha256': context['sha256'], 'records': records,
                 'new_native_attempts': 0, 'new_model_calls': 0,
                 'scope': 'Four exposed source pairs, two conditions; all four fixed controllers. '
                          'Hindsight choice is an upper bound on this finite library, not a learned policy. '
                          'A crossing between two weak controllers can coexist with a common stronger controller. '
                          'These full rollouts do not match intermediate physical states or isolate a local intervention. '
                          'No crossing does not rule out untested recoveries or other program pairs.',
                 'learned_method_admitted': False})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(); report = analyze(); write_new(args.out, report)
    print(json.dumps({'pairs_and_conditions': len(report['records']),
                      'with_completion_choice_headroom': sum(r['oracle_extra_completions'] > 0 for r in report['records']),
                      'new_native_attempts': 0}), flush=True)


if __name__ == '__main__':
    main()
