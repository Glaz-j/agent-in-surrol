"""Replay all original submission constraints with only the compiler substituted."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, verify_seal, write_new
from repro.skill_group_revision.continual import validate_update, prefix
from repro.skill_group_reachability.compiler import compile_groups
from scripts.run_skill_group_continual_v3 import implementation


def diagnose(root):
    manifest = verify_seal(read(root/'manifest.json'))
    if manifest['implementation'] != implementation():
        raise ValueError('Frozen experiment implementation changed')
    base = root/'search/order0/joint/stage2'
    view = read(base/'view.json')
    result = read(base/'proposal/result.json')
    response = base/'proposal/response.body'
    if result['status'] != 'invalid_proposal' or result['response_sha256'] != sha(response):
        raise ValueError('Expected unchanged rejected response')
    value = json.loads(read(response)['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
    parent_paths = [root/'parents'/f'{i}.json' for i in prefix(manifest['orders'][0], 2)]
    parents = {int(p.stem):read(p) for p in parent_paths}
    current = {'candidate':view['current_candidate'], 'policy':view['current_policy']}
    registry = {'candidate_ids':view['reserved_candidate_ids'], 'version_ids':view['reserved_version_ids']}
    if view['branch'] != 'joint' or view['stage'] != 2:
        raise ValueError('Unexpected request identity')
    def validate():
        validate_update(value, parents, current, 'joint', registry, candidate_prefix='o0_joint_s2_')
    outcomes = {}
    for name in ('prior', 'revised'):
        try:
            if name == 'prior':
                validate()
            else:
                # Substitute one function in this isolated diagnostic process.
                # No frozen module, proposal, registry or request is rewritten.
                with patch('repro.skill_group_revision.proposal.compile_groups', compile_groups):
                    validate()
            outcomes[name] = {'population_valid':True}
        except (ValueError, TypeError, KeyError, IndexError, SyntaxError) as exc:
            outcomes[name] = {'population_valid':False, 'error_type':type(exc).__name__, 'error':str(exc)}
    inputs = [root/'manifest.json', base/'view.json', base/'proposal/result.json', response, *parent_paths]
    sources = [Path(__file__), *sorted((ROOT/'repro/skill_group_reachability').glob('*.py'))]
    return {'schema':'skill-reachability-population-diagnostic-v1',
            'manifest_sha256':manifest['sha256'],
            'inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in inputs},
            'diagnostic_implementation':{p.relative_to(ROOT).as_posix():sha(p) for p in sources},
            'outcomes':outcomes, 'candidate_count':len(value['candidates']),
            'model_calls':0, 'physical_attempts':0,
            'scope':'Exact exposed response under original candidate, ancestry, registry, structure and native validation constraints; only compiler substitution. Not a rerun or physical benefit claim.'}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    report=diagnose(args.root.resolve())
    write_new(args.out,report)
    print(json.dumps(report['outcomes']),flush=True)
