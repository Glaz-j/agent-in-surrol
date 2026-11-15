"""Structured, side-effect-free binding-edit policies and output contracts."""
import ast
import copy
import textwrap

from repro.program_learning.diagnosis import obj, TEXT
from repro.program_learning.artifacts import digest

OPERATIONS=('keep','refresh','refresh_xy','refresh_z')
KEYS={'observation_object','direct_field','origin_fields','operators','coordinate_reads',
      'dependencies','observation_dependencies','current_roles','suffix_direct_roles',
      'intervening_motion_statements','kind','scaled_delta','scaled_delta_norm',
      'fresh_holding','observation_age_fractions','remaining_fraction','updates_left',
      'single_arm_motion','open_command'}
FIELDS={'grasp_point','object_pos','tip_pos','place_point','desired_goal','world_scale',
        'object_yaw','tip_euler','jaw_opening','success_radius','step','steps_left','holding','arm','n_arms'}
ROLES={p+s for p in ('target','target0','target1') for s in ('_x','_y','_z','_vector')}
ROLES|={'jaw','jaw0','jaw1'}|{'argument_'+s for s in (
    'arm','target_yaw','target_pitch','target_angle0','target_angle1','tol','step_clip','max_steps')}
STRINGS=KEYS|FIELDS|ROLES|set(OPERATIONS)|{'observation','vector3','scalar','','target','_x','_y','_z','_vector',
    'Add','Sub','Mult','Div','USub','UAdd','Mod','FloorDiv','And','Or','Not'}
BUILTINS={'abs':abs,'min':min,'max':max,'sum':sum,'len':len,'range':range,
          'enumerate':enumerate,'zip':zip,'float':float,'int':int,'bool':bool,
          'list':list,'tuple':tuple,'dict':dict,'any':any,'all':all}
BODY=obj({'id':TEXT,'rationale':TEXT,'policy_body':TEXT,'failure_boundary':TEXT})
TOOL={'type':'function','function':{'name':'submit_binding_policies',
    'description':'Submit two transferable Python policies choosing source-binding operations.',
    'parameters':obj({'policies':{'type':'array','minItems':2,'maxItems':2,'items':BODY}})}}

SYSTEM='''Synthesize transferable source-binding repair policies for code-controlled robots.
Return exactly two Python function bodies for policy(bindings, context), using
the submit_binding_policies tool. Each body returns a list of operation strings,
one per binding in the supplied order: keep, refresh, refresh_xy, refresh_z.
refresh uses the fresh independently recomputed binding. keep preserves its old
value. The two coordinate operations are only valid for kind=vector3: replace
x/y or z with fresh coordinates, preserving the other coordinates. Observation
objects and scalars support only keep/refresh. Do not return numeric targets.

The input has no original variable names, task or seed labels, absolute positions,
future executed traces or evaluator success. Bindings are ordered by first source
definition, invariant to variable renaming. Syntactic descriptors are evidence,
not labels of intent or staleness. Direct fields and dependency indices describe
the remaining code's observation/assignment slice. current_roles are direct uses
in the next original motion; suffix_direct_roles are later direct uses until
rebinding. They are not proof of causal effect. scaled_delta is fresh-minus-old
divided by public world_scale; its scalar entries need not be physical lengths.
Observation objects have an empty delta. Holding and observation age are public.

context gives remaining_fraction, updates_left, single_arm_motion, open_command.
Only one binding-edit site per episode is available; return all keep when there
is no remaining horizon or update slot. A rule may wait for a later site. Paid
shadow observations occur regardless of the selected operation. Original source
motion and simple bounded endpoint physical recovery remain enabled. Evaluate a
repair by eventual task completion and total cost, not only local discrepancy.

Use only bindings, context, locally assigned variables and ordinary numeric/list
builtins. No imports, helpers, closures, while loops, recursion, global state,
or generator expressions: use list comprehensions for any/all/sum arguments.
attributes other than get/append/extend/startswith/endswith, or side effects on the inputs. For loops
and comprehensions must range over bindings, enumerate(bindings), or a field of
a binding obtained from that iteration. Do not inspect the length/order as a
program identity, dispatch on literal binding indices, memorize scene values or
refer to compiler state. String literals must be documented field/role/operator/
operation names. Numeric constants must have absolute value <=100. Finish with
an explicit return. Prefer simple executable rules with a stated failure boundary.

When paired continuation feedback is supplied, its branches share a reached
state, then apply the listed edits before running the remaining program. It is
development evidence on exposed programs. Do not invent results, infer transfer
from these examples, or promise to outperform a fixed rule without execution.
'''


def validate_body(body):
    if type(body) is not str or not body.strip() or len(body)>12000:
        raise ValueError('bounded nonempty policy body required')
    tree=ast.parse(body)
    if not tree.body or not isinstance(tree.body[-1],ast.Return):
        raise ValueError('policy must end with an explicit return')
    forbidden=(ast.Import,ast.ImportFrom,ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,
               ast.Global,ast.Nonlocal,ast.Lambda,ast.While,ast.With,ast.Try,ast.Raise,
               ast.Await,ast.Yield,ast.YieldFrom,ast.NamedExpr,ast.Delete,ast.Pow,ast.GeneratorExp)
    if len(list(ast.walk(tree)))>1000 or any(isinstance(n,forbidden) for n in ast.walk(tree)):
        raise ValueError('unsupported policy construct')
    locals_={n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
    if locals_ & ({'bindings','context'}|set(BUILTINS)) or any(n.startswith('pl_') for n in locals_):
        raise ValueError('reserved policy binding')
    loop_bindings=set()
    for n in ast.walk(tree):
        if isinstance(n,(ast.For,ast.comprehension)):
            iterator=n.iter
            if isinstance(iterator,ast.Name) and iterator.id=='bindings':
                if not isinstance(n.target,ast.Name):raise ValueError('binding iteration target required')
                loop_bindings.add(n.target.id)
            elif (isinstance(iterator,ast.Call) and isinstance(iterator.func,ast.Name)
                    and iterator.func.id=='enumerate' and len(iterator.args)==1
                    and isinstance(iterator.args[0],ast.Name) and iterator.args[0].id=='bindings'):
                if not isinstance(n.target,(ast.List,ast.Tuple)) or len(n.target.elts)!=2 or not all(isinstance(v,ast.Name) for v in n.target.elts):
                    raise ValueError('enumeration pair required')
                loop_bindings.add(n.target.elts[1].id)
    for n in ast.walk(tree):
        if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load) and n.id not in locals_|{'bindings','context'}|set(BUILTINS):
            raise ValueError('undeclared policy input')
        if isinstance(n,ast.Attribute) and isinstance(n.ctx,ast.Store):
            raise ValueError('attribute mutation forbidden')
        if (isinstance(n,ast.Subscript) and isinstance(n.value,ast.Name) and n.value.id=='bindings'
                and isinstance(n.slice,ast.Constant)):
            raise ValueError('literal binding identity access forbidden')
        if isinstance(n,ast.Attribute) and n.attr not in ('get','append','extend','startswith','endswith'):
            raise ValueError('unsupported policy attribute')
        if isinstance(n,ast.Constant):
            if isinstance(n.value,str) and n.value not in STRINGS:
                raise ValueError('undocumented or identity string')
            if type(n.value) in (int,float) and (not -100<=n.value<=100):
                raise ValueError('out-of-contract numeric constant')
        if isinstance(n,ast.Call):
            if isinstance(n.func,ast.Name) and n.func.id not in BUILTINS:
                raise ValueError('unsupported policy call')
            if not isinstance(n.func,(ast.Name,ast.Attribute)):
                raise ValueError('indirect policy call')
            if isinstance(n.func,ast.Name) and n.func.id=='range':
                raise ValueError('iterate supplied bindings, not an arbitrary range')
        if isinstance(n,(ast.For,ast.comprehension)):
            iterator=n.iter
            if isinstance(iterator,ast.Name) and iterator.id=='bindings':continue
            if (isinstance(iterator,ast.Call) and isinstance(iterator.func,ast.Name)
                    and iterator.func.id=='enumerate' and len(iterator.args)==1
                    and isinstance(iterator.args[0],ast.Name) and iterator.args[0].id=='bindings'):continue
            if isinstance(iterator,ast.Subscript) and isinstance(iterator.value,ast.Name) and iterator.value.id in loop_bindings:continue
            raise ValueError('unbounded or output-dependent policy iteration')
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in loop_bindings for t in n.targets):
            raise ValueError('do not rebind an input iteration variable')
    return body


def evaluate(body, inputs):
    validate_body(body)
    scope={'__builtins__':BUILTINS}
    exec('def policy(bindings, context):\n'+textwrap.indent(body,'    '),scope)
    copied=copy.deepcopy(inputs)
    result=scope['policy'](copied['bindings'],copied['context'])
    if copied!=inputs:raise ValueError('policy mutated its input')
    if type(result) is not list or len(result)!=len(inputs['bindings']):
        raise ValueError('one operation per binding required')
    for op,binding in zip(result,inputs['bindings']):
        if op not in OPERATIONS or op in ('refresh_xy','refresh_z') and binding['kind']!='vector3':
            raise ValueError('invalid binding operation')
    if (inputs['context']['updates_left']==0 or inputs['context']['remaining_fraction']==0) and any(op!='keep' for op in result):
        raise ValueError('policy edits without remaining budget')
    return result


def validate_population(value, inputs=()):
    import re
    if type(value) is not dict or set(value)!={'policies'} or type(value['policies']) is not list or len(value['policies'])!=2:
        raise ValueError('exactly two binding policies required')
    ids=[];hashes=[]
    for row in value['policies']:
        if type(row) is not dict or set(row)!={'id','rationale','policy_body','failure_boundary'}:
            raise ValueError('policy fields differ')
        if any(type(v) is not str or not v.strip() for v in row.values()) or not re.fullmatch('[a-z][a-z0-9_]{0,39}',row['id']):
            raise ValueError('invalid proposal text or identifier')
        validate_body(row['policy_body'])
        for example in inputs:
            evaluate(row['policy_body'],example)
            for field in ('updates_left','remaining_fraction'):
                exhausted=copy.deepcopy(example);exhausted['context'][field]=0
                evaluate(row['policy_body'],exhausted)
        ids.append(row['id']);hashes.append(digest(ast.dump(ast.parse(row['policy_body']),include_attributes=False)))
    if len(set(ids))!=2 or len(set(hashes))!=2:
        raise ValueError('two distinct policy bodies and identifiers required')
    return value
