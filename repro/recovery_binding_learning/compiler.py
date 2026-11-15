"""Compile generated binding operations while retaining native source actions."""
import ast
import copy
import inspect

from repro.program_learning.artifacts import digest
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_rebinding.compiler import plan
from repro.recovery_online_binding.compiler import application as fixed_application,log_payload
from .context import extract,features
from .proposal import validate_body,OPERATIONS

NONE="return ['keep' for binding in bindings]"
PARTIAL='''ops = ['keep' for binding in bindings]
if context['updates_left'] == 0 or context['remaining_fraction'] == 0 or not context['single_arm_motion']:
    return ops
chosen = []
distance = 0.0
for index, binding in enumerate(bindings):
    if binding['kind'] == 'vector3' and binding['direct_field'] in ('grasp_point', 'object_pos', 'tip_pos', 'place_point', 'desired_goal') and binding['observation_dependencies']:
        chosen.append(index)
        distance = max(distance, binding['scaled_delta_norm'])
if chosen and len(chosen) < len(bindings) and distance >= 0.001:
    for index, binding in enumerate(bindings):
        if index in chosen:
            ops[index] = 'refresh'
return ops'''
XY=PARTIAL.replace("ops[index] = 'refresh'","ops[index] = 'refresh_xy'")
FIXED={'none':NONE,'partial':PARTIAL,'xy':XY}


class Materialize(ast.NodeTransformer):
    """The native candidate checker supports list, not generator comprehensions."""
    def visit_GeneratorExp(self,node):
        self.generic_visit(node)
        return ast.copy_location(ast.ListComp(elt=node.elt,generators=node.generators),node)

COMMIT='''
def pl_binding_commit(old, fresh, operation):
    if operation == 'refresh':
        return fresh
    if operation not in ('refresh_xy', 'refresh_z'):
        raise ValueError('unsupported committed binding operation')
    if isinstance(old, np.ndarray):
        if np.asarray(old).shape != (3,):
            raise ValueError('three-vector array required')
        changed = np.array(old, copy=True)
    elif isinstance(old, (list, tuple)) and len(old) == 3:
        changed = list(old)
    else:
        raise ValueError('unsupported coordinate container')
    for coordinate in ((0, 1) if operation == 'refresh_xy' else (2,)):
        changed[coordinate] = fresh[coordinate]
    return tuple(changed) if isinstance(old, tuple) else changed
'''


def application(parent,base,ref,body):
    validate_body(body)
    app=fixed_application(parent,base,ref,'none')
    scaffold=app.pop('online_binding')
    motions={m['statement']:m for m in plan(parent['responses'])['motions'] if m['recipes']}
    specs={i:extract(parent,m) for i,m in motions.items()}
    candidate=copy.deepcopy(app['program']['candidate'])
    header=ast.parse(candidate['cells'][0]['code'])
    decision=next(n for n in header.body if isinstance(n,ast.FunctionDef) and n.name=='pl_online_decide')
    decision.args.args.append(ast.arg(arg='spec'))
    decision.body=ast.parse('''payload = pl_binding_features(spec, before, fresh, step=step, horizon=HORIZON, scale=scale, used=used)
unchanged = json.dumps(payload, sort_keys=True)
operations = pl_binding_policy(payload['bindings'], payload['context'])
if json.dumps(payload, sort_keys=True) != unchanged:
    raise ValueError('binding policy changed its inputs')
if not isinstance(operations, list) or len(operations) != len(spec['private_roots']):
    raise ValueError('one operation per source binding required')
for operation, binding in zip(operations, payload['bindings']):
    if operation not in ('keep', 'refresh', 'refresh_xy', 'refresh_z'):
        raise ValueError('unknown binding operation')
    if operation in ('refresh_xy', 'refresh_z') and binding['kind'] != 'vector3':
        raise ValueError('coordinate edit requires a vector')
if (used >= 1 or step >= HORIZON) and any(operation != 'keep' for operation in operations):
    raise ValueError('binding update budget exceeded')
by_name = dict(zip(spec['private_roots'], operations))
selected = sorted(name for name in roots if by_name[name] != 'keep')
return selected, bool(selected), operations, by_name
'''.replace('HORIZON',str(parent['max_episode_steps']))).body
    # Compiler-owned numerical preparation and commit functions are separate
    # from the generated policy, whose free names are independently validated.
    helper=ast.parse(inspect.getsource(features)).body[0];helper.name='pl_binding_features'
    policy=ast.FunctionDef(name='pl_binding_policy',
        args=ast.arguments(posonlyargs=[],args=[ast.arg(arg='bindings'),ast.arg(arg='context')],
                           kwonlyargs=[],kw_defaults=[],defaults=[]),
        body=ast.parse(body).body,decorator_list=[])
    header.body=ast.parse('import math').body+header.body+[helper,policy]+ast.parse(COMMIT).body
    candidate['cells'][0]['code']=ast.unparse(ast.fix_missing_locations(Materialize().visit(header)))
    blocks=iter(scaffold['blocks']);current=None;changed=0
    for cell in candidate['cells'][1:]:
        tree=ast.parse(cell['code'])
        for node in tree.body:
            if (isinstance(node,ast.Assign) and isinstance(node.value,ast.Call)
                    and isinstance(node.value.func,ast.Name) and node.value.func.id=='pl_online_decide'):
                current=next(blocks)
                node.value.args.append(ast.parse(repr(specs[current['statement']]),mode='eval').body)
                node.targets[0]=ast.Tuple(elts=[ast.Name(id=n,ctx=ast.Store()) for n in (
                    'pl_online_selected','pl_online_trigger','pl_binding_operations','pl_binding_by_name')],ctx=ast.Store())
            payload=log_payload(node,'ONLINE_BINDING_SITE')
            if payload is not None:
                node.value.args[0].left.value='BINDING_POLICY_SITE '
                for i,k in enumerate(payload.keys):
                    if k.value=='distance_m':
                        payload.keys[i]=ast.Constant('operations')
                        payload.values[i]=ast.Name(id='pl_binding_operations',ctx=ast.Load())
            if isinstance(node,ast.If) and 'in pl_online_selected' in ast.unparse(node.test):
                if current is None:raise ValueError('commit lacks source context')
                if len(node.body)!=1 or not isinstance(node.body[0],ast.Assign):
                    raise ValueError('unexpected source commit')
                assignment=node.body[0];name=assignment.targets[0].id
                assignment.value=ast.Call(func=ast.Name(id='pl_binding_commit',ctx=ast.Load()),
                    args=[ast.Name(id=name,ctx=ast.Load()),assignment.value,
                          ast.Subscript(value=ast.Name(id='pl_binding_by_name',ctx=ast.Load()),
                                        slice=ast.Constant(name),ctx=ast.Load())],keywords=[])
            if log_payload(node,'MEMORY_PATCH_EVENT') is not None:
                current=None;changed+=1
        cell['code']=ast.unparse(ast.fix_missing_locations(tree))
    if next(blocks,None) is not None or current is not None or changed!=len(specs):
        raise ValueError('incomplete policy instrumentation')
    candidate.pop('candidate_sha256',None)
    app['program']=candidate_program(parent,validate_candidate(candidate),ref)
    app['binding_policy']={'schema':'generated-binding-policy-v1','body':body,
        'body_sha256':digest(ast.dump(ast.parse(body),include_attributes=False)),
        'blocks':[{**b,'context':specs[b['statement']]} for b in scaffold['blocks']],
        'source_statements_sha256':scaffold['source_statements_sha256'],
        'native_header_sha256':scaffold['native_header_sha256'],
        'operations':list(OPERATIONS),'update_budget':1,
        'scope':'Generated pure binding policy; original source, observation schedule and physical recovery retained. '
                'Private variable names are only used by the compiler to apply ordered operations.'}
    return app
