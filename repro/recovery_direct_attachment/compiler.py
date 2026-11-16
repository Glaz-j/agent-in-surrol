"""Use the unchanged native monitor compiler and verify source preservation."""
import ast

from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import digest
from repro.monitor_learning.compiler import compile_pair
from repro.recovery_discovery.ablation import SIMPLE_MONITOR, SIMPLE_REPAIR
from repro.recovery_grasp_tolerance.baseline import BODY, MONITOR

ARMS = ('instrumented', 'endpoint', 'regrasp')
INVERSE = {'pl_observe': 'state', 'pl_move': 'move_to', 'pl_grip': 'set_gripper', 'pl_both': 'move_to_both'}


def source_preservation(original_cells, candidate_cells):
    if len(candidate_cells) != len(original_cells)+1:
        raise ValueError('one native header plus every original source cell required')
    class Restore(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in INVERSE:
                return ast.copy_location(ast.Attribute(value=ast.Name(id='robo', ctx=ast.Load()),
                    attr=INVERSE[node.id], ctx=node.ctx), node)
            return node
    fingerprints = []
    for before, after in zip(original_cells, candidate_cells[1:]):
        original = ast.dump(ast.parse(before['code']), include_attributes=False)
        restored = ast.dump(Restore().visit(ast.parse(after['code'])), include_attributes=False)
        if original != restored: raise ValueError('native attachment changed source AST beyond API wrapping')
        fingerprints.append(digest(original))
    return {'source_cells': len(original_cells), 'restored_source_ast_sha256': fingerprints,
            'only_native_api_wrapping': True}


def pair(arm):
    if arm not in ARMS: raise ValueError('unknown direct-attachment arm')
    monitor, body = (('False', 'return result') if arm == 'instrumented' else
                     (SIMPLE_MONITOR, SIMPLE_REPAIR) if arm == 'endpoint' else (MONITOR, BODY))
    return {'id': 'direct_'+arm, 'rationale': 'Existing fixed recovery through the original native endpoint wrapper.',
            'policy_rules': [], 'monitor_expression': monitor, 'repair_body': body,
            'failure_boundary': 'Native horizon and two-invocation cap unchanged; no binding refresh or learned capability claim.'}


def application(parent, arm, ref):
    app = compile_pair(parent, pair(arm), 'never' if arm == 'instrumented' else 'always', ref)
    if app['policy_edits']: raise ValueError('source action edits forbidden')
    app['direct_attachment'] = {'arm': arm, 'parent_sha256': parent['sha256'],
        **source_preservation(python_cells(parent['responses']), app['program']['candidate']['cells']),
        'scope': 'Native monitor/repair wrapper only; no binding recipe reconstruction, layout edits or source-variable writes.'}
    return app
