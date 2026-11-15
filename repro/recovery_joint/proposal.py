"""Model contract for new recovery behavior, with actions/layout held fixed."""
import ast
from repro.program_learning.diagnosis import obj, TEXT
from repro.program_learning.artifacts import digest
from .compiler import validate_body

BODY = obj({'id': TEXT, 'rationale': TEXT, 'repair_body': TEXT, 'failure_boundary': TEXT})
TOOL = {'type': 'function', 'function': {'name': 'submit_recovery_bodies',
    'description': 'Submit two distinct local executable recovery bodies for the unchanged source continuation.',
    'parameters': obj({'bodies': {'type': 'array', 'minItems': 2, 'maxItems': 2, 'items': BODY}})}}
SYSTEM = '''Discover reusable multi-step recovery behavior for code-as-policy robots.
Submit exactly two local Python function bodies. You may revise actual behavior,
including bounded sequences of observation, motion and gripper actions. Do not
modify the base task program, its action parameters, checkpoint layout, evaluator
or step budget. The original source suffix continues after the recovery returns.

The body receives state, previous, result, target, gripper, arm, yaw, pitch, tol,
speed, cap and budget. state is freshly observed on the selected arm; previous
is the earlier cached observation. budget is the current remaining physical
budget. result is the last public Move return, which can precede a gripper action.
The body must finish with an explicit `return result` (or another public Move
return) and may return earlier. Recheck budget and termination during multi-step
recovery and reserve enough steps for the actual source continuation.

Allowed context is these arguments, robo, np, math, local variables and ordinary
Python numeric/container/iteration builtins. No imports, helper definitions,
global/nonlocal changes, source-global variables, file/network access, private
members, compiler bookkeeping or task/seed identity. Do not read success/solved
flags: task outcomes are training labels, not a deployed recovery input. Avoid
fixed scene coordinates; derive targets from public relative geometry and the
current operation. The supplied API reference defines the public action methods.

Training probes invoke each body after one unconditional fresh-state check,
then run the entire remaining source with no further intervention. Paired gains,
regressions and costs therefore refer to this continuation policy. Learned
applicability is fitted separately for each exact body; a code change invalidates
the old body's labels. Repeated deployment is validated in separate full episodes.
Execution evidence stays attached to its body and source program. A low-value
trigger region does not alone establish that the body is wrong. Propose new
behavior where the existing behaviors cannot complete the continuation, and
explain the expected physical change and failure boundary. Never invent results.
'''


def validate_population(value, used_ids=()):
    import re
    if type(value) is not dict or set(value) != {'bodies'} or type(value['bodies']) is not list or len(value['bodies']) != 2:
        raise ValueError('exactly two recovery bodies required')
    ids, hashes = [], []
    for body in value['bodies']:
        if type(body) is not dict or set(body) != {'id', 'rationale', 'repair_body', 'failure_boundary'}:
            raise ValueError('recovery proposal fields differ')
        if any(not isinstance(v, str) or not v.strip() for v in body.values()):
            raise ValueError('nonempty recovery proposal strings required')
        if not re.fullmatch('[a-z][a-z0-9_]{0,39}', body['id']):
            raise ValueError('invalid recovery identifier')
        validate_body(body['repair_body'])
        ids.append(body['id'])
        hashes.append(digest(ast.dump(ast.parse(body['repair_body']), include_attributes=False)))
    if len(set(ids)) != 2 or set(ids) & set(used_ids):
        raise ValueError('reused recovery identifier')
    if len(set(hashes)) != 2:
        raise ValueError('identical recovery bodies')
    return value
