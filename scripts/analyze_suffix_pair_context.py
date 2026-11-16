"""Bind distinguishable continuation inputs to audited equal physical prefixes."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_suffix_context.dependencies import extract
from repro.recovery_suffix_pairs.constructor import source
from scripts import run_recovery_suffix_pair_parity as parity

RUN = ROOT/'runs/recovery-suffix-pair-parity-v1-20261116'
PROOF = ROOT/'results/recovery-suffix-pair-parity-v1-20261116/final-audit.json'


def analyze():
    manifest = parity.verify(RUN); proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or not proof['all_native_parity']
            or proof['manifest_sha256'] != manifest['sha256'] or proof['terminal_sha256'] != sha(RUN/'results.json')
            or proof['auditor_sha256'] != sha(parity.__file__)):
        raise ValueError('complete successful native parity required')
    for path, expected in proof['raw_inputs'].items():
        if sha(RUN/path) != expected:
            raise ValueError('audited pair evidence drift')
    records = []
    for case, native in zip(manifest['cases'], proof['pairs']):
        if native['case'] != case['id'] or not native['parity']:
            raise ValueError('native pair/source mapping differs')
        parents = {arm: read(RUN/'prepared'/arm/(case['id']+'.json'))['program'] for arm in parity.ARMS}
        allocation = case['allocation']; relevant = set(allocation['expression_inputs']) | {allocation['binding']}
        roots = []
        for _, _, statement in source(parents['snapshot'])[2][:allocation['boundary']]:
            if isinstance(statement, ast.Assign) and isinstance(statement.targets[0], ast.Name):
                name = statement.targets[0].id
                if name in relevant and name not in roots:
                    roots.append(name)
        if set(roots) != relevant:
            raise ValueError('incomplete canonical live-binding input')
        contexts = {arm: extract(parent, start_statement=allocation['boundary'], roots=roots)
                    for arm, parent in parents.items()}
        features = {arm: c['features'] for arm, c in contexts.items()}
        records.append({'case': case['id'], 'equal_native_prefix_and_motion_arguments': native['parity'],
            'step': native['boundary']['step'], 'remaining_steps': native['boundary']['public_state'][0]['steps_left'],
            'private_root_mapping': roots, 'features': features,
            'continuation_inputs_differ': features['snapshot'] != features['inline'],
            'first_target_z_dependencies': {a: f['events'][0]['argument_binding_dependencies']['xyz_z'] for a, f in features.items()},
            'recovery_effect_measured': False})
    return seal({'schema': 'matched-native-prefix-continuation-context-v1', 'script_sha256': sha(__file__),
        'extractor_sha256': sha(ROOT/'repro/recovery_suffix_context/dependencies.py'), 'native_audit_sha256': sha(PROOF),
        'records': records, 'pair_count': len(records),
        'distinguishable_pairs': sum(r['continuation_inputs_differ'] for r in records),
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Source information differs while observed native behavior agrees. No evidence yet of differing optimal repairs, gains over a universal fixed controller, or cross-program recovery transfer.'})


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); report = analyze(); write_new(a.out, report)
    print(json.dumps({k: report[k] for k in ('pair_count', 'distinguishable_pairs', 'new_native_attempts')}), flush=True)


if __name__ == '__main__':
    main()
