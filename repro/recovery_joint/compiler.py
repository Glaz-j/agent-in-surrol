"""Replace only recovery behavior/applicability in a frozen base candidate."""
import ast
import copy
import hashlib

from repro.adaptive_monitor.proposal import compile_candidate
from repro.monitor_learning.compiler import validate_pair
from repro.program_learning.artifacts import digest
from .applicability import monitor_expression


def body_digest(body):
    if not isinstance(body, str) or not body.strip():
        raise ValueError('nonempty executable recovery body required')
    return hashlib.sha256(body.encode('utf-8')).hexdigest()


def validate_body(body):
    """Constrain the generated body to public local recovery context.

    This complements the existing native candidate validator; it is not a
    complete Python security or non-memorization proof.
    """
    body_digest(body)
    tree = ast.parse(body)
    local = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    allowed = {'state', 'previous', 'result', 'target', 'gripper', 'arm', 'yaw', 'pitch',
               'tol', 'speed', 'cap', 'budget', 'robo', 'np', 'math', 'range', 'enumerate',
               'zip', 'len', 'min', 'max', 'abs', 'int', 'float', 'bool', 'list', 'tuple',
               'dict', 'sum', 'round'}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if node.id.startswith(('pl_', 'ev_')):
                raise ValueError('recovery touches compiler-owned state')
            if isinstance(node.ctx, ast.Load) and node.id not in local | allowed:
                raise ValueError('recovery reads undeclared source context')
        if isinstance(node, ast.Attribute) and (node.attr.startswith('_') or node.attr in ('task', 'seed', 'success', 'solved')):
            raise ValueError('recovery reads identity/private/evaluator state')
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Import,
                             ast.ImportFrom, ast.Global, ast.Nonlocal)):
            raise ValueError('recovery must remain a local function body')
    validate_pair({'id': 'body_validation', 'rationale': 'Local public recovery context.',
                   'policy_rules': [], 'monitor_expression': 'True', 'repair_body': body,
                   'failure_boundary': 'Requires full native validation.'})
    return body


def candidate(base, *, body, candidate_id, model=None, fixed_monitor=None):
    """Fresh-state training uses fixed_monitor='True'; learned uses model.

    Both are deployed with the original fixed-check transport. All checkpoint
    observation costs remain paid. Action edits and checkpoint layout are held
    constant so generated-body and learned-trigger effects can be separated.
    """
    if (model is None) == (fixed_monitor is None):
        raise ValueError('exactly one learned model or fixed monitor required')
    validate_body(body)
    h = body_digest(body)
    if model is not None and model['body_sha256'] != h:
        raise ValueError('applicability labels belong to a different recovery body')
    result = copy.deepcopy(base)
    result['pair']['id'] = candidate_id
    result['pair']['repair_body'] = body
    result['pair']['monitor_expression'] = monitor_expression(model) if model is not None else fixed_monitor
    result['pair']['rationale'] = 'Fixed base actions/layout; recovery body and its applicability are explicitly bound.'
    result['pair']['failure_boundary'] = 'Empirical paired continuation effects require fresh complete-episode and transfer validation.'
    validate_pair(result['pair'])
    if result['layout'] != base['layout'] or result['pair']['policy_rules'] != base['pair']['policy_rules']:
        raise ValueError('joint recovery altered frozen actions or layout')
    return result


def application(parent, base, ref, *, body, candidate_id, model=None, fixed_monitor=None):
    proposal = candidate(base, body=body, candidate_id=candidate_id, model=model, fixed_monitor=fixed_monitor)
    result = compile_candidate(parent, proposal, ref)
    result['joint_recovery'] = {'body_sha256': body_digest(body),
                              'applicability_sha256': model['sha256'] if model is not None else None,
                              'fixed_monitor': fixed_monitor,
                              'base_actions_sha256': digest(base['pair']['policy_rules']),
                              'base_layout_sha256': digest(base['layout']),
                              'native_executor': 'unchanged fixed-check transport',
                              'observation_cost': 'fresh state query at every available checked boundary'}
    return result
