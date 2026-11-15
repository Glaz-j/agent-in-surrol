"""Describe frozen proposal rejections without editing or admitting candidates."""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from repro.recovery_grasp_synthesis.proposal import validate_population
from repro.repair.candidate import SCHEMA, validate_candidate
from scripts import run_grasp_recovery_synthesis as generation

# Fixed minimal reproducer of a stage-indexed union variable. This is not a
# replacement recovery program and performs no simulation or model request.
REPRODUCER = '''
for stage in range(4):
    if stage == 0:
        command = robo.move_to([0, 0, 0], 1)
    elif stage == 1:
        command = robo.move_to([0, 0, 0], 1)
    elif stage == 2:
        command = robo.set_gripper(True, steps=2)
    else:
        blocked = command.jaws_blocked
'''


def failure(call):
    try:
        call()
    except (ValueError, TypeError, SyntaxError) as exc:
        return {'type': type(exc).__name__, 'reason': str(exc)}
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    source = ROOT/'runs/recovery-grasp-synthesis-v1-20261116-002'
    proof_path = ROOT/'results/recovery-grasp-synthesis-v1-20261116/final-audit.json'
    proof = verify_seal(read(proof_path)); generation.verify(source)
    assert proof['complete_accounting']
    for name, h in proof['raw_inputs'].items():
        assert sha(source/name) == h
    rows = []
    for branch in generation.BRANCHES:
        folder = source/'proposals'/branch
        raw = read(folder/'response.body')
        value = json.loads(raw['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
        record = read(folder/'result.json')
        error = failure(lambda: validate_population(value))
        assert (error is None) == (record['status'] == 'valid_proposal')
        entries = []
        for item in value['programs']:
            entries.append({'id': item.get('id'), 'identifier_length': len(item.get('id', '')),
                'monitor_attributes': sorted({n.attr for n in ast.walk(ast.parse(item['monitor_expression'], mode='eval'))
                                              if isinstance(n, ast.Attribute)})})
        rows.append({'branch': branch, 'recorded_status': record['status'],
                     'reproduced_error': error, 'entries': entries})
    payload = {'schema': SCHEMA, 'task': 'NeedlePick', 'source_bundle_sha256': '0'*64,
        'parent_policy_sha256': '0'*64, 'cells': [{'title': 'stage type diagnostic', 'code': REPRODUCER}],
        'finish': {'status': 'stuck', 'summary': 'Static diagnostic only.'}}
    error = failure(lambda: validate_candidate(payload))
    assert error and error['reason'] == 'not a public Move field: jaws_blocked'
    class Move:
        pass
    class Gripper:
        jaws_blocked = True
    class Stub:
        def __init__(self): self.calls = []
        def move_to(self, *a, **k): self.calls.append('Move'); return Move()
        def set_gripper(self, *a, **k): self.calls.append('Gripper'); return Gripper()
    stub = Stub(); context = {'robo': stub}
    exec(compile(REPRODUCER, '<fixed-stage-type-reproducer>', 'exec'), context)
    assert context['blocked'] is True and stub.calls == ['Move', 'Move', 'Gripper']
    report = seal({'schema': 'grasp-synthesis-rejection-diagnostic-v1', 'script_sha256': sha(__file__),
        'generation_audit_sha256': sha(proof_path), 'proposal_validation': rows,
        'stage_type_reproducer': {'code': REPRODUCER, 'static_rejection': error,
            'stub_execution_passed': True, 'return_types': stub.calls,
            'interpretation': 'The conservative checker rejects a valid stage-correlated Gripper access in this minimal example. This does not prove the full candidate valid or effective.'},
        'scope': 'Diagnostic only. Frozen rejection labels and candidate bytes are unchanged. No candidate admitted or physically executed by this script.',
        'native_attempts': 0, 'model_calls': 0})
    write_new(args.out, report)
    print(json.dumps({'proposal_validation': rows, 'minimal_stage_type_false_rejection': True}), flush=True)


if __name__ == '__main__': main()
