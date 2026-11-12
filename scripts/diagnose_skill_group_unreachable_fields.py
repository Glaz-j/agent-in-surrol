"""Static counterfactual for a field rejection in an unreachable specialized tail.

This is not a production compiler or a new learning experiment. Frozen source,
submitted versions and experiment outcomes are never changed.
"""
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new, validate_program
from repro.program_learning.analysis import python_cells
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.skill_groups.compiler import extract_cells
from repro.skill_group_suites.compiler import specialized_prelude


def counterfactual(source):
    """Neutralize only result.jaws_blocked after a direct outer move return.

    Retain every statement and binding: deleting unreachable assignments can
    change Python's lexical-local classification before the return.
    """
    tree = ast.parse(source)
    sites = []
    before_bindings = [ast.dump(n) for n in ast.walk(tree)
                       if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))]
    for function in tree.body:
        if not (isinstance(function, ast.FunctionDef)
                and function.name.startswith('hs_version_') and function.name.endswith('_move_to')):
            continue
        boundary = next((i for i, node in enumerate(function.body) if isinstance(node, ast.Return)), None)
        if boundary is None:
            continue

        class Neutralize(ast.NodeTransformer):
            def visit_FunctionDef(self, node): return node
            def visit_AsyncFunctionDef(self, node): return node
            def visit_ClassDef(self, node): return node
            def visit_Lambda(self, node): return node

            def visit_Attribute(self, node):
                if (isinstance(node.ctx, ast.Load) and node.attr == 'jaws_blocked'
                        and isinstance(node.value, ast.Name) and node.value.id == 'result'):
                    sites.append({'function': function.name, 'return_line': function.body[boundary].lineno,
                                  'field_line': node.lineno, 'field': 'result.jaws_blocked'})
                    return ast.copy_location(ast.Constant(False), node)
                return self.generic_visit(node)

        function.body[boundary + 1:] = [Neutralize().visit(n) for n in function.body[boundary + 1:]]
    after_bindings = [ast.dump(n) for n in ast.walk(tree)
                      if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del))]
    if before_bindings != after_bindings:
        raise ValueError('diagnostic changed lexical bindings')
    return ast.unparse(ast.fix_missing_locations(tree)), sites


def diagnose(root):
    proposal = root / 'search/order0/joint/stage2/proposal'
    response_path = proposal / 'response.body'
    result = read(proposal / 'result.json')
    if result['status'] != 'invalid_proposal' or result['response_sha256'] != sha(response_path):
        raise ValueError('expected exact rejected response')
    rejection_path = proposal.parent / 'rejection.json'
    if read(rejection_path)['validation_feedback'] != 'not a public Move field: jaws_blocked':
        raise ValueError('unexpected rejection')
    response = read(response_path)
    submission = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
    candidates = [c for c in submission['candidates'] if any('jaws_blocked' in v['body'] for v in c['versions'])]
    if len(candidates) != 1:
        raise ValueError('expected one affected candidate')
    view_path = proposal.parent / 'view.json'
    manifest_path = root / 'manifest.json'
    inputs = {p.relative_to(ROOT).as_posix(): sha(p)
              for p in (response_path, proposal / 'result.json', rejection_path, view_path, manifest_path)}
    manifest = read(manifest_path)
    programs = sorted({c['program'] for c in manifest['cases'] if c['split'] == 'development'})
    rows = []
    for index in programs:
        path = root / 'parents' / f'{index}.json'
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        parent = read(path)
        bundle, _ = validate_program(parent)
        scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
        cells = [{'title': f'source-{i}', 'code': c['code']} for i, c in enumerate(python_cells(parent['responses']))]
        candidate = candidates[0]
        changed, graph = extract_cells(cells, candidate['structure'], scope)
        finish = next(json.loads(c['function']['arguments']) for r in parent['responses']
                      for c in r.get('tool_calls', []) if c['function']['name'] == 'finish')
        for version in candidate['versions']:
            policy = {'kind': 'fixed', 'version': version['id']}
            original = specialized_prelude(graph, candidate['versions'], policy, parent['max_episode_steps'])
            altered, sites = counterfactual(original)
            row = {'parent': index, 'candidate': candidate['id'], 'fixed_version': version['id'], 'unreachable_sites': sites}
            for label, prelude in (('frozen', original), ('unreachable_field_neutralized', altered)):
                variant = [dict(c) for c in changed]
                variant[0]['code'] = prelude + '\n\n' + variant[0]['code']
                try:
                    validate_candidate({'schema': SCHEMA, 'task': parent['task'],
                        'source_bundle_sha256': bundle['bundle_sha256'],
                        'parent_policy_sha256': parent['source_policy_sha256'], 'cells': variant, 'finish': finish})
                    row[label] = {'native_validation_passed': True}
                except (ValueError, TypeError, SyntaxError, KeyError) as exc:
                    row[label] = {'native_validation_passed': False, 'error_type': type(exc).__name__, 'error': str(exc)}
            rows.append(row)
    source_paths = [Path(__file__), ROOT / 'repro/skill_group_suites/compiler.py',
                    ROOT / 'repro/skill_group_suites/suites.py', ROOT / 'repro/skill_group_flow/constants.py',
                    ROOT / 'repro/repair/candidate.py']
    return {'schema': 'skill-unreachable-field-diagnostic-v1', 'inputs': inputs,
            'implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in source_paths}, 'rows': rows,
            'summary': {label: {'passed': sum(r[label]['native_validation_passed'] for r in rows), 'combinations': len(rows)}
                        for label in ('frozen', 'unreachable_field_neutralized')},
            'new_model_calls': 0, 'new_native_episodes': 0,
            'scope': 'Only the exposed rejected proposal and static native validation. No generated version is changed in a run; no learned-skill efficacy, compiler generality or physical equivalence claim.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = diagnose(args.root.resolve())
    write_new(args.out, report)
    print(json.dumps(report['summary']), flush=True)
