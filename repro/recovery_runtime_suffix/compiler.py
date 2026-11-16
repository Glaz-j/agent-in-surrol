"""Pass literal future-operation metadata without changing original actions."""
import ast
import copy
import json

from repro.program_learning.analysis import python_cells
from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.monitor_learning.compiler import validate_pair
from repro.recovery_joint.compiler import validate_body, body_digest
from repro.recovery_direct_attachment.compiler import application as direct_application, source_preservation
from .context import contexts, UNKNOWN


class ValidationAlias(ast.NodeTransformer):
    """Allow one additional read-only formal argument in existing local checks."""
    def visit_Name(self, node):
        if node.id == 'continuation':
            if not isinstance(node.ctx, ast.Load): raise ValueError('continuation is read-only')
            return ast.copy_location(ast.Name(id='previous', ctx=node.ctx), node)
        return node


def validate(body, monitor):
    # The alias is used only for the inherited name whitelist; the executable
    # candidate retains the real continuation argument and native validation.
    body_tree = ValidationAlias().visit(ast.parse(body))
    monitor_tree = ValidationAlias().visit(ast.parse(monitor, mode='eval'))
    validate_body(ast.unparse(body_tree))
    validate_pair({'id': 'runtime_suffix', 'rationale': 'Read-only source-derived suffix context.',
        'policy_rules': [], 'monitor_expression': ast.unparse(monitor_tree),
        'repair_body': ast.unparse(body_tree), 'failure_boundary': 'Native validation and paired execution required.'})
    for node in ast.walk(ast.parse(monitor, mode='eval')):
        if isinstance(node, ast.Attribute) and node.attr in ('seed', 'task', 'success', 'solved', 'step'):
            raise ValueError('monitor reads identity/evaluator/absolute clock')


def application(parent, ref, *, body, monitor, masked=False):
    if type(masked) is not bool: raise ValueError('explicit context masking mode required')
    validate(body, monitor)
    app = direct_application(parent, 'regrasp', ref)
    candidate = copy.deepcopy(app['program']['candidate'])
    plan = contexts(parent); by_statement = {p['statement']: p for p in plan}
    header = ast.parse(candidate['cells'][0]['code'])
    original_header = copy.deepcopy(header)
    functions = {n.name: n for n in header.body if isinstance(n, ast.FunctionDef)}
    for name, text in (('pl_monitor', 'return bool('+monitor+')'), ('pl_repair', body)):
        functions[name].args.args.append(ast.arg(arg='continuation'))
        functions[name].body = ast.parse(text).body
    move = functions['pl_move']
    move.args.kwonlyargs.append(ast.arg(arg='continuation')); move.args.kw_defaults.append(ast.Constant(None))
    calls = [n for n in ast.walk(move) if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Name) and n.func.id in ('pl_monitor', 'pl_repair')]
    if len(calls) != 2: raise ValueError('expected exactly one monitor and repair dispatch')
    for call in calls: call.args.append(ast.Name(id='continuation', ctx=ast.Load()))
    events = [n.value for n in ast.walk(move) if isinstance(n, ast.Assign)
        and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'event']
    if len(events) != 1 or not isinstance(events[0], ast.Dict): raise ValueError('native monitor event missing')
    events[0].keys.append(ast.Constant('continuation')); events[0].values.append(ast.Name(id='continuation', ctx=ast.Load()))
    # Prove that all preexisting runtime scaffolding is retained after removing
    # only the declared context plumbing and restoring replaceable bodies.
    restored_header = copy.deepcopy(header)
    old_functions = {n.name: n for n in original_header.body if isinstance(n, ast.FunctionDef)}
    new_functions = {n.name: n for n in restored_header.body if isinstance(n, ast.FunctionDef)}
    for name in ('pl_monitor', 'pl_repair'):
        new_functions[name].args.args.pop()
        new_functions[name].body = copy.deepcopy(old_functions[name].body)
    restored_move = new_functions['pl_move']
    restored_move.args.kwonlyargs.pop(); restored_move.args.kw_defaults.pop()
    for node in ast.walk(restored_move):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ('pl_monitor', 'pl_repair'):
            node.args.pop()
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name) and node.targets[0].id == 'event'):
            node.value.keys.pop(); node.value.values.pop()
    if ast.dump(restored_header, include_attributes=False) != ast.dump(original_header, include_attributes=False):
        raise ValueError('context plumbing changed native recovery scaffolding')
    candidate['cells'][0]['code'] = ast.unparse(ast.fix_missing_locations(header))
    index, attached, restored_cells = 0, [], [candidate['cells'][0]]
    for cell in candidate['cells'][1:]:
        tree = ast.parse(cell['code'])
        for statement in tree.body:
            if index in by_statement:
                moves = [n for n in ast.walk(statement) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Name) and n.func.id == 'pl_move']
                if len(moves) != 1: raise ValueError('source move annotation site differs')
                descriptor = UNKNOWN if masked else by_statement[index]['descriptor']
                moves[0].keywords.append(ast.keyword(arg='continuation', value=ast.parse(repr(descriptor), mode='eval').body))
                attached.append(index)
            index += 1
        cell['code'] = ast.unparse(ast.fix_missing_locations(tree))
        restored = copy.deepcopy(tree)
        for call in ast.walk(restored):
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'pl_move':
                keywords = [k for k in call.keywords if k.arg == 'continuation']
                if len(keywords) != 1: raise ValueError('every source move requires one context')
                call.keywords = [k for k in call.keywords if k.arg != 'continuation']
        restored_cells.append({'code': ast.unparse(restored)})
    if attached != list(by_statement): raise ValueError('context/source coverage differs')
    preservation = source_preservation(python_cells(parent['responses']), restored_cells)
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    # The old attachment proof covers only pure wrapping. Replace it with the
    # explicit extended proof instead of retaining a misleading old claim.
    app.pop('direct_attachment')
    app['runtime_suffix'] = {'schema': 'runtime-operation-suffix-v1', 'masked': masked,
        'body_sha256': body_digest(body), 'monitor_expression': monitor,
        'sites': json.loads(json.dumps(plan)), 'source_preservation_after_removing_context': preservation,
        'restored_runtime_ast_sha256': digest(ast.dump(restored_header, include_attributes=False)),
        'context_sha256': digest([UNKNOWN if masked else p['descriptor'] for p in plan]),
        'scope': 'Only API wrapping and literal read-only context arguments added. No action arguments, source variables, checkpoint positions or native budgets changed. Context caps are source declarations, not predicted costs or necessary continuation conditions.'}
    return app
