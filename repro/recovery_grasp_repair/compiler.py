"""Replace only endpoint applicability and repair code, keeping source actions."""
import ast
import copy

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.monitor_learning.compiler import validate_pair
from repro.recovery_joint.compiler import validate_body, body_digest


def application(parent, baseline, ref, *, body, monitor):
    validate_body(body)
    pair = {'id': 'local_grasp_repair', 'rationale': 'Explicit public-state applicability and multi-step repair.',
            'policy_rules': [], 'monitor_expression': monitor, 'repair_body': body,
            'failure_boundary': 'Native two-invocation limit and total horizon retained; recovery may consume continuation budget.'}
    validate_pair(pair)
    if any(isinstance(n, ast.Attribute) and n.attr in ('seed', 'task', 'success', 'solved')
           for n in ast.walk(ast.parse(monitor, mode='eval'))):
        raise ValueError('monitor cannot read task/seed/evaluator identity')
    if baseline['program']['source_policy_sha256'] != parent['source_policy_sha256']:
        raise ValueError('repair scaffold belongs to a different original source')
    if 'binding_policy' not in baseline: raise ValueError('reviewed binding scaffold required')
    app = copy.deepcopy(baseline); candidate = copy.deepcopy(app['program']['candidate'])
    header = ast.parse(candidate['cells'][0]['code'])
    targets = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
               for name in ('pl_monitor', 'pl_repair')}
    if any(len(v) != 1 for v in targets.values()): raise ValueError('unique native repair functions required')
    retained = [ast.dump(n, include_attributes=False) for n in header.body
                if not (isinstance(n, ast.FunctionDef) and n.name in targets)]
    targets['pl_monitor'][0].body = ast.parse('return bool('+monitor+')').body
    targets['pl_repair'][0].body = ast.parse(body).body
    candidate['cells'][0]['code'] = ast.unparse(ast.fix_missing_locations(header))
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app['local_grasp_repair'] = {'schema': 'local-multistep-grasp-repair-v1',
        'body': body, 'body_sha256': body_digest(body), 'monitor_expression': monitor,
        'baseline_program_sha256': baseline['program']['sha256'],
        'retained_header_ast_sha256': digest(retained),
        'retained_source_cells_sha256': digest(candidate['cells'][1:]),
        'scope': 'Only pl_monitor/pl_repair bodies replaced. Binding policy, native source actions, observation sites, two-invocation limit and native horizon unchanged.'}
    return app
