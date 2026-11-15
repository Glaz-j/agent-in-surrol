"""Compile a validated effect portfolio, retaining native source and budgets."""
import ast
import copy
import inspect

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint.compiler import application as base_application, validate_body, body_digest
from repro.recovery_joint.applicability import EXPRESSIONS
from repro.recovery_joint.anchored import GUARD
from .model import validate, packed, pl_policy_predict, pl_policy_choose


def entries_checked(entries, base):
    if not isinstance(entries, list) or not 2 <= len(entries) <= 4 or len({e['id'] for e in entries}) != len(entries):
        raise ValueError('two to four distinct bodies required')
    ordered = sorted(entries, key=lambda e: e['id'])
    contracts = []
    for entry in ordered:
        if set(entry) != {'id', 'body', 'model'}:
            raise ValueError('body/model entries required')
        validate_body(entry['body'])
        validate(entry['model'])
        if body_digest(entry['body']) != entry['model']['body_sha256']:
            raise ValueError('body labels differ')
        contracts.append(entry['model']['contract'])
    if any(c != contracts[0] for c in contracts):
        raise ValueError('portfolio mixes training policy contracts')
    fixed = [e for e in ordered if e['id'] == 'fixed_simple']
    if len(fixed) != 1 or fixed[0]['body'] != base['pair']['repair_body']:
        raise ValueError('unchanged simple baseline required')
    if (contracts[0]['baseline_body_sha256'] != body_digest(base['pair']['repair_body'])
            or contracts[0]['baseline_monitor'] != base['pair']['monitor_expression']):
        raise ValueError('training baseline differs from deployment anchor')
    return ordered


def application(parent, base, ref, entries, *, candidate_id):
    ordered = entries_checked(entries, base)
    baseline_index = next(i for i, e in enumerate(ordered) if e['id'] == 'fixed_simple')
    app = base_application(parent, base, ref, body=base['pair']['repair_body'],
                           fixed_monitor=base['pair']['monitor_expression'], candidate_id=candidate_id)
    candidate = copy.deepcopy(app['program']['candidate'])
    cells = candidate['cells']
    header = ast.parse(cells[0]['code'])
    original = [ast.dump(n, include_attributes=False) for n in header.body
                if not (isinstance(n, ast.FunctionDef) and n.name in ('pl_monitor', 'pl_repair'))]
    definitions = {name: [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == name]
                   for name in ('pl_monitor', 'pl_repair')}
    if any(len(v) != 1 for v in definitions.values()):
        raise ValueError('native functions not unique')
    # Capture the choice in the monitor. Native execution increments repair_count
    # before calling the body, so recomputing the choice in the body is incorrect.
    monitor = "pl_policy_selected[0] = -1\npolicy_features = []\npolicy_active = False\n"
    monitor += 'if '+GUARD+':\n'
    monitor += '    policy_features = ['+', '.join(EXPRESSIONS)+', pl_repair_count[0]/2.]\n'
    monitor += '    policy_active = bool('+base['pair']['monitor_expression']+')\n'
    monitor += f'    pl_policy_selected[0] = pl_policy_choose(pl_policy_models, policy_features, {baseline_index}, policy_active)\n'
    monitor += ("print('POLICY_RELATIVE_CHOICE ' + json.dumps({'features': policy_features, 'baseline_active': policy_active, "
                "'selected_index': pl_policy_selected[0], 'repair_invocations_before': pl_repair_count[0]}, sort_keys=True))\n"
                "return pl_policy_selected[0] >= 0")
    definitions['pl_monitor'][0].body = ast.parse(monitor).body
    repair = []
    for index, entry in enumerate(ordered):
        repair.append(ast.If(test=ast.parse(f'pl_policy_selected[0] == {index}', mode='eval').body,
                             body=ast.parse(entry['body']).body, orelse=[]))
    repair.append(ast.parse('return result').body[0])
    definitions['pl_repair'][0].body = repair
    observed = [ast.dump(n, include_attributes=False) for n in header.body
                if not (isinstance(n, ast.FunctionDef) and n.name in ('pl_monitor', 'pl_repair'))]
    if observed != original:
        raise ValueError('native transport or physical budget changed')
    helper = ('pl_policy_models = '+repr([packed(e['model']) for e in ordered])+'\npl_policy_selected = [-1]\n'
              +inspect.getsource(pl_policy_predict)+'\n'+inspect.getsource(pl_policy_choose))
    header.body.extend(ast.parse(helper).body)
    cells[0]['code'] = ast.unparse(ast.fix_missing_locations(header))
    candidate.pop('candidate_sha256', None)
    app['program'] = candidate_program(parent, validate_candidate(candidate), ref)
    app.pop('joint_recovery')
    app['policy_relative_portfolio'] = {
        'entries': [{'id': e['id'], 'body_sha256': body_digest(e['body']), 'model_sha256': e['model']['sha256']} for e in ordered],
        'baseline_index': baseline_index, 'contract': ordered[0]['model']['contract'],
        'native_transport_sha256': digest(original), 'source_cells_sha256': digest(cells[1:]),
        'scope': 'Compiler-owned selection reads public state and its own native invocation count. '
                 'Generated bodies are unchanged and cannot access that bookkeeping. No policy-improvement guarantee.'}
    return app
