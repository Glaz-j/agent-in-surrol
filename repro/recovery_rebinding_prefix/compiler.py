"""Delay only the existing refresh recipes using the public execution clock.

This is an explicitly scheduled intervention diagnostic, not fault detection.
No simulator fault flag, evaluator outcome or extra observation is consulted.
"""
import ast
import copy

from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_rebinding.compiler import application as original_application


def delay_recipes(cells, original_counts, inserted, mode, activation_step):
    if type(activation_step) is not int or activation_step < 1:
        raise ValueError('positive predefined activation step required')
    if mode not in ('all', 'open_jaw') or len(cells)-1 != len(original_counts):
        raise ValueError('source cell mapping differs')
    lookup = {item['statement']: item for item in inserted}
    if len(lookup) != len(inserted):
        raise ValueError('duplicate refresh statement')
    result, source_index, covered = copy.deepcopy(cells), 0, set()
    for cell, original_count in zip(result[1:], original_counts):
        tree = ast.parse(cell['code'])
        rebuilt, cursor = [], 0
        for _ in range(original_count):
            item = lookup.get(source_index)
            if item is not None:
                count = len(item['recipes']) if mode == 'all' else 1
                if count < 1 or cursor+count >= len(tree.body):
                    raise ValueError('refresh/source mapping differs')
                guard = ast.parse('pl_clock[0] >= '+str(activation_step), mode='eval').body
                rebuilt.append(ast.If(test=guard, body=tree.body[cursor:cursor+count], orelse=[]))
                cursor += count
                covered.add(source_index)
            if cursor >= len(tree.body):
                raise ValueError('missing original statement')
            rebuilt.append(tree.body[cursor])
            cursor += 1
            source_index += 1
        if cursor != len(tree.body):
            raise ValueError('unaccounted compiled statements')
        tree.body = rebuilt
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
    if covered != set(lookup):
        raise ValueError('unmapped refresh recipe')
    return result


def application(parent, pair, ref, *, mode, endpoint, activation_step=6):
    app = original_application(parent, pair, ref, mode=mode, endpoint=endpoint)
    candidate = copy.deepcopy(app['program']['candidate'])
    counts = [len(ast.parse(c['code']).body) for c in python_cells(parent['responses'])]
    candidate['cells'] = delay_recipes(candidate['cells'], counts,
        app['binding_refresh']['inserted'], mode, activation_step)
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['binding_refresh']['activation_step'] = activation_step
    app['binding_refresh']['activation_source'] = 'Public pl_clock; predefined diagnostic boundary, not inferred fault onset.'
    return app
