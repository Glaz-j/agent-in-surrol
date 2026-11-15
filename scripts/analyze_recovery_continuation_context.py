"""Bind post-hoc operation examples to their actual compiled continuations.

This is a source inspection, not a learned representation or a causal test.
It never executes source code, fits a selector or changes a frozen experiment.
"""
import argparse
import ast
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, verify_seal, write_new
from repro.boundary_learning.compiler import strip_checkpoint


def next_source(out, row, checkpoint):
    directory = (out / row['result_path']).parent
    result = read(directory/'result.json')
    if (not row['valid'] or result != row['result']
            or sha(directory/'result.json') != row['receipt']['result_sha256']):
        raise ValueError('episode result binding differs')
    path = directory/'program.json'
    if sha(path) != result['evidence_sha256']['program.json']:
        raise ValueError('native program evidence changed')
    program = verify_seal(read(path))
    if program['sha256'] != result['program_sha256']:
        raise ValueError('executed program differs')
    cells = program['candidate']['cells']
    for index, cell in enumerate(cells[1:]):
        nodes = ast.parse(cell['code']).body
        strip_checkpoint(cell)
        call = nodes[-1].value
        if len(call.args) != 1 or not isinstance(call.args[0], ast.Constant) or call.args[0].value != index:
            raise ValueError('checkpoint/cell mapping differs')
    if type(checkpoint) is not int or not 0 <= checkpoint < len(cells)-1:
        raise ValueError('checkpoint outside source cells')
    next_index = checkpoint + 2  # Runtime cell is zero; checkpoint zero ends cell one.
    if next_index >= len(cells):
        return {'checkpoint': checkpoint, 'program_sha256': program['sha256'], 'next_cell': None}
    following = cells[next_index]
    statements = strip_checkpoint(following)
    if not statements:
        raise ValueError('empty following source cell')
    code = ast.unparse(ast.Module(body=statements, type_ignores=[]))
    # Bind the following compiled cell to the actual executed workspace when
    # execution reached it. Absence is explicitly not treated as execution.
    # Interventions also occupy native cells, so source position is NOT the
    # workspace file number. Match exact ASTs including the unique snapshot.
    expected = ast.dump(ast.parse(following['code']), include_attributes=False)
    executed = []
    for workspace, expected_sha in result['evidence_sha256'].items():
        if not re.fullmatch(r'workspace/cell_\d+\.py', workspace):
            continue
        if sha(directory/workspace) != expected_sha:
            raise ValueError('native workspace evidence changed')
        actual = ast.dump(ast.parse((directory/workspace).read_text(encoding='utf-8')), include_attributes=False)
        if actual == expected:
            executed.append(workspace)
    first = statements[0]
    mentioned = [n.func.id for n in ast.walk(first)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                 and n.func.id in ('pl_move', 'pl_grip', 'pl_both', 'pl_observe')]
    return {'checkpoint': checkpoint, 'program_sha256': program['sha256'],
            'next_cell': following['title'], 'next_cell_executed': bool(executed),
            'matching_native_workspace_cells': executed,
            'next_cell_statements': code, 'next_cell_ast_sha256': digest(ast.dump(ast.parse(code))),
            'first_statement': ast.unparse(first), 'first_statement_wrapper_mentions': mentioned,
            'scope': 'Syntactic wrapper mentions, not a branch prediction or proof of recovery necessity.'}


def analyze(out, alias_path):
    alias = read(alias_path)
    if alias['schema'] != 'recovery-applicability-operation-aliasing-v1':
        raise ValueError('operation-aliasing evidence required')
    terminal = read(out/'results.json')
    record_path = out/'learning/fixed_simple/record.json'
    if sha(record_path) != terminal['record_sha256']['fixed_simple']:
        raise ValueError('training record differs from terminal study')
    record = read(record_path)
    if record['model']['sha256'] != alias['simple_model_sha256']:
        raise ValueError('operation diagnostic uses another fitted model')
    regions = {}
    for name, region in alias['training_regions'].items():
        examples = []
        for member in region['members']:
            match = re.fullmatch(r'body-[0-9a-f]{64}/(.+)/(\d+)/check', member['sample_id'])
            if not match:
                raise ValueError('unsupported training sample identity')
            cid, checkpoint = match.group(1), int(match.group(2))
            examples.append({'sample_id': member['sample_id'],
                             **next_source(out, record['controls'][cid], checkpoint)})
        regions[name] = examples
    matrix_path = out/'matrices/screening/joint_learned.json'
    if sha(matrix_path) != terminal['screening_matrices']['joint_learned']:
        raise ValueError('screening matrix differs from terminal study')
    matrix = read(matrix_path)
    screening = [{'case': item['case'],
                  **next_source(out, matrix[item['case']], item['checkpoint'])}
                 for item in alias['screening_divergences']]
    return {'schema': 'recovery-continuation-context-inspection-v1',
            'operation_aliasing_sha256': sha(alias_path), 'terminal_sha256': sha(out/'results.json'),
            'training_record_sha256': sha(record_path), 'screening_matrix_sha256': sha(matrix_path),
            'analyzer_sha256': sha(__file__), 'training_regions': regions, 'screening': screening,
            'new_native_attempts': 0, 'new_model_requests': 0,
            'scope': 'Post-hoc inspection of exposed cases. Exact compiled source and available next-cell '
                     'workspace evidence, not a causal intervention or a fresh evaluation result.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--aliasing', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.root.resolve(), args.aliasing.resolve())
    if args.out.exists():
        if read(args.out) != result:
            raise ValueError('stored continuation inspection differs')
    else:
        write_new(args.out, result)
    print(json.dumps({'training_regions': len(result['training_regions']),
                      'screening_cases': len(result['screening']),
                      'next_statements': [r['first_statement_wrapper_mentions'] for r in result['screening']]}))


if __name__ == '__main__':
    main()
