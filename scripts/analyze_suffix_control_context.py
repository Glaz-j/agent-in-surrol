"""Check whether the source contrast remains after actual recovery calls."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_rebinding.compiler import motion_calls
from repro.recovery_suffix_pairs.constructor import source
from scripts import run_suffix_pair_controls_v2 as driver
from scripts import run_suffix_pair_controls as base

RUN = ROOT/'runs/recovery-suffix-pair-controls-v2-20261116'
PROOF = ROOT/'results/recovery-suffix-pair-controls-v2-20261116/final-audit.json'


def remaining_edited_uses(parent, allocation, monitor_index):
    ordinal, lookup = 0, {}
    for index, (_, _, statement) in enumerate(source(parent)[2]):
        calls = motion_calls(statement)
        if not calls:
            continue
        if len(calls) != 1 or not isinstance(statement, (ast.Assign, ast.Expr)):
            raise ValueError('dynamic source-motion ordinal cannot be inferred')
        if calls[0].func.attr == 'move_to':
            lookup[index] = ordinal; ordinal += 1
    if type(monitor_index) is not int or not 0 <= monitor_index < ordinal:
        raise ValueError('observed monitor index outside source motions')
    result = []
    for use in allocation['uses']:
        if use['statement'] not in lookup:
            raise ValueError('edited use is not an audited single-arm source move')
        if lookup[use['statement']] > monitor_index:
            result.append({**use, 'monitor_index': lookup[use['statement']]})
    return result


def analyze():
    manifest = verify_seal(read(RUN/'manifest.json')); proof = verify_seal(read(PROOF))
    with driver.context():
        expected = driver.implementation()
    if (manifest['implementation'] != expected or not proof['complete_accounting']
            or proof['manifest_sha256'] != manifest['sha256']
            or proof['terminal_sha256'] != sha(RUN/'results.json') or proof['auditor_sha256'] != sha(base.__file__)):
        raise ValueError('complete audited control matrix required')
    for path, expected_hash in proof['raw_inputs'].items():
        if sha(RUN/path) != expected_hash:
            raise ValueError('raw native evidence drift')
    cases = {c['id']: c for c in manifest['cases']}
    if len(proof['records']) != manifest['planned_slots']:
        raise ValueError('incomplete planned-slot coverage')
    records = []
    for record in proof['records']:
        c = cases[record['case']]
        row = {'arm': record['arm'], 'case': record['case'], 'supported': record['supported'],
               'qualified': record.get('qualified', False), 'recoveries': []}
        if row['supported'] and row['qualified']:
            parent = read(RUN/'parents'/f"{c['program']}.json")
            for repair in record['repairs']:
                remaining = remaining_edited_uses(parent, c['allocation'], repair['index'])
                row['recoveries'].append({'monitor_index': repair['index'], 'start_step': repair['step'],
                    'physical_steps': repair['repair_steps'], 'remaining_edited_uses': remaining,
                    'source_contrast_still_in_future': bool(remaining)})
        records.append(row)
    recoveries = [e for r in records for e in r['recoveries']]
    return seal({'schema': 'suffix-controls-remaining-source-contrast-v1', 'script_sha256': sha(__file__),
        'primary_audit_sha256': sha(PROOF), 'records': records,
        'invocations': len(recoveries), 'invocations_with_remaining_contrast': sum(e['source_contrast_still_in_future'] for e in recoveries),
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Observed source-move ordinals locate the code contrast after recovery. A remaining read is not proof of a different optimal repair; an already-consumed read cannot support that particular continuation claim. These are whole-controller rollouts, not matched single-site intervention labels.'})


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); result = analyze(); write_new(a.out, result)
    print(json.dumps({k: result[k] for k in ('invocations', 'invocations_with_remaining_contrast', 'new_native_attempts')}), flush=True)


if __name__ == '__main__': main()
