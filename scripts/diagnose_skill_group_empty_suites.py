"""Replay one rejected submission through old and suite-preserving compilers."""
import argparse
import ast
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, write_new
from repro.program_learning.analysis import python_cells
from repro.skill_groups.compiler import extract_cells
from repro.skill_group_flow.compiler import compile_groups as old_compile, specialized_prelude as old_prelude
from repro.skill_group_suites.compiler import compile_groups as new_compile, specialized_prelude as new_prelude


def diagnose(root):
    source = root/'search/order0/fixed/stage1/proposal/response.body'
    response = read(source)
    submitted = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
    inputs = {source.relative_to(ROOT).as_posix(): sha(source)}
    rows = []
    for candidate in submitted['candidates']:
        for index in (3, 4, 5, 6):
            path = root/'parents'/f'{index}.json'
            inputs[path.relative_to(ROOT).as_posix()] = sha(path)
            parent = read(path)
            cells = [{'title': str(i), 'code': c['code']} for i, c in enumerate(python_cells(parent['responses']))]
            _, graph = extract_cells(cells, candidate['structure'], 'psm')
            for version in candidate['versions']:
                policy = {'kind': 'fixed', 'version': version['id']}
                row = {'candidate': candidate['id'], 'parent': index, 'version': version['id']}
                for label, prelude, compile_groups in (('frozen', old_prelude, old_compile), ('revised', new_prelude, new_compile)):
                    result = {}
                    text = prelude(graph, candidate['versions'], policy, parent['max_episode_steps'])
                    try:
                        ast.parse(text)
                        result['syntax_valid'] = True
                    except SyntaxError as exc:
                        result.update(syntax_valid=False, syntax_error=str(exc), line=exc.lineno)
                        lines = text.splitlines()
                        result['context'] = lines[max(0, exc.lineno-4):exc.lineno+2]
                    try:
                        compiled = compile_groups(parent, candidate['structure'], candidate['versions'],
                            {'kind': 'empty_suite_compile_diagnostic', 'candidate': candidate['id']}, policy)
                        result.update(native_validation_passed=True, program_sha256=compiled['program']['sha256'])
                    except (ValueError, TypeError, SyntaxError, KeyError) as exc:
                        result.update(native_validation_passed=False, error_type=type(exc).__name__, error=str(exc))
                    row[label] = result
                rows.append(row)
    sources = [Path(__file__), ROOT/'repro/skill_group_flow/compiler.py', ROOT/'repro/skill_group_flow/constants.py',
               ROOT/'repro/skill_group_specialization/compiler.py', ROOT/'repro/skill_group_suites/compiler.py',
               ROOT/'repro/skill_group_suites/suites.py']
    return {'schema': 'empty-suite-compiler-diagnostic-v1', 'inputs': inputs,
        'implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in sources}, 'rows': rows,
        'summary': {label: {'syntax_valid': sum(r[label]['syntax_valid'] for r in rows),
                           'native_validation_passed': sum(r[label]['native_validation_passed'] for r in rows),
                           'combinations': len(rows)} for label in ('frozen', 'revised')},
        'new_model_calls': 0, 'new_native_episodes': 0,
        'scope': 'Static replay of an exposed rejected proposal. The frozen study and its rejection remain unchanged. Compilation is not task performance or evidence of skill learning.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = diagnose(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps(result['summary']))


if __name__ == '__main__':
    main()
