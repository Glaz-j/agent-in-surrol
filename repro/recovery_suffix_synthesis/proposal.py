"""Shared synthesis contract; runtime context is an explicit treatment."""
import ast
import copy
import re

from repro.program_learning.artifacts import digest
from repro.recovery_grasp_synthesis.proposal import SYSTEM as LOCAL_SYSTEM, TOOL as LOCAL_TOOL
from repro.recovery_runtime_suffix.compiler import validate

BRANCHES = ('matched_context', 'matched_blind', 'unfed_context')
TOOL = copy.deepcopy(LOCAL_TOOL)
properties = TOOL['function']['parameters']['properties']['programs']['items']['properties']
# Break shared schema aliases before constraining only the identifier.
properties = {name: copy.deepcopy(value) for name,value in properties.items()}
properties['id'].update(pattern='^[a-z][a-z0-9_]{0,39}$', maxLength=40)
TOOL['function']['parameters']['properties']['programs']['items']['properties'] = properties

CONTEXT_CONTRACT = '''
Runtime continuation experiment:
The existing full fixed-progress wrapper is active for every compared recovery:
angle-free single-arm moves use two-step native chunks; an unfinished closed-jaw
chunk with <=0.5 mm net tip movement causes a paid State query; holding permits
an early yield, and an immediate identical target can then return zero steps.
Explicit rotations, simultaneous-arm moves and gripper calls stay intact.
Its Python source is supplied. Native completion, not local motion completion,
is the objective. Do not fabricate Move fields or reinterpret unreached as reached.

The monitor and body additionally receive read-only continuation:
(complete, operations), with operations an immutable tuple in source order.
Each operation is (opcode, arm, jaw0, jaw1, declared_cap, conditional_not_done).
Opcodes: 0=State query, 1=single-arm move, 2=simultaneous-arm move, 3=gripper.
Arm is literal 0/1, -1=both, None=dynamic. Jaw is 1=positive/open,
-1=nonpositive/close, None=unknown/not applicable; only both-arm moves use jaw1.
Caps are positive source literals/defaults or None, and count simultaneous
physical steps once. Caps are NOT predicted durations or lower bounds. State
queries have no physical cap but are charged. conditional_not_done marks the
exact source guard if not robo.done. Other unknown control flow ends extraction:
complete=False means only a known prefix, not an empty completed task.

This describes future operation types and declared caps only. It supplies no
future evaluated targets, attachment requirements, success predictions or free
observations. Do not treat every future operation as necessary or assume that
spending the sum of all caps is required. It does not enable jumps, source
variable writes, source rewriting, or a chosen resume instruction. Source
continues normally after return. State queries requested in a body remain paid.
Use current physical evidence and budget together with any available context;
unknown context must be handled as unknown, not proof that no work remains.
The same candidate may be evaluated under its predicate and a fixed predicate,
and with actual context or the unknown mask. Body guards must remain valid.
'''


def system(branch):
    if branch not in BRANCHES: raise ValueError('unknown synthesis branch')
    instruction = ('For this branch continuation is always (False, ()). Do not read or refer to continuation in either generated function. Use the same current-state/move/budget inputs as the local baseline.'
        if branch == 'matched_blind' else
        'For this branch the actual source-derived continuation is available. It may be used by either generated function; do not branch on task/source/variable names or numeric correspondence IDs.')
    return LOCAL_SYSTEM + CONTEXT_CONTRACT + '\n' + instruction


def validate_population(value, branch):
    if branch not in BRANCHES: raise ValueError('unknown synthesis branch')
    if type(value) is not dict or set(value) != {'programs'} or type(value['programs']) is not list or len(value['programs']) != 2:
        raise ValueError('exactly two recovery programs required')
    ids, bodies = [], []
    expected = {'id','rationale','monitor_expression','repair_body','failure_boundary'}
    for item in value['programs']:
        if type(item) is not dict or set(item) != expected or any(type(v) is not str or not v.strip() for v in item.values()):
            raise ValueError('nonempty explicit proposal fields required')
        if not re.fullmatch('[a-z][a-z0-9_]{0,39}', item['id']): raise ValueError('invalid identifier')
        validate(item['repair_body'], item['monitor_expression'])
        trees = [ast.parse(item['repair_body']), ast.parse(item['monitor_expression'],mode='eval')]
        if branch == 'matched_blind' and any(isinstance(n,ast.Name) and n.id=='continuation' for t in trees for n in ast.walk(t)):
            raise ValueError('blind candidate reads the withheld runtime feature')
        ids.append(item['id']); bodies.append(digest(ast.dump(trees[0],include_attributes=False)))
    if len(set(ids)) != 2 or len(set(bodies)) != 2: raise ValueError('two distinct identifiers and recovery bodies required')
    return value
