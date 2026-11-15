"""Name-independent structural context and current-observation differences.

The extractor supplies syntactic evidence, not labels such as 'stale' or 'intent'.
Private source-root names map returned operations to the original bindings; they
never enter the generated policy's input. Unsupported recipes are rejected.
"""
import ast
import math

from repro.program_learning.analysis import python_cells, root_name, names, ACTUATE
from repro.recovery_memory.compiler import checked_slice
from repro.recovery_rebinding.compiler import motion_calls, jaw_expression

FIELDS = frozenset(('grasp_point','object_pos','tip_pos','place_point','desired_goal',
                    'world_scale','object_yaw','tip_euler','jaw_opening','success_radius',
                    'step','steps_left','holding','arm','n_arms'))


def statements(parent):
    return [n for c in python_cells(parent['responses']) for n in ast.parse(c['code']).body]


def direct_field(node):
    if not isinstance(node, ast.Assign) or not isinstance(node.targets[0], ast.Name):
        return None
    value = node.value
    if isinstance(value, ast.Call):
        f=value.func
        wrapper=(isinstance(f,ast.Name) and f.id in ('list','tuple') or
                 isinstance(f,ast.Attribute) and isinstance(f.value,ast.Name)
                 and f.value.id=='np' and f.attr in ('array','copy'))
        if wrapper and len(value.args)==1:
            value=value.args[0]
    return value.attr if isinstance(value,ast.Attribute) and value.attr in FIELDS else None


def current_roles(statement):
    """Direct syntactic reads by public motion argument/target coordinate."""
    calls=motion_calls(statement)
    if len(calls)!=1:
        raise ValueError('one source motion required')
    call=calls[0];kw={k.arg:k.value for k in call.keywords}
    slots=((0,'xyz','target'),(1,'gripper','jaw')) if call.func.attr=='move_to' else (
        (0,'xyz0','target0'),(1,'gripper0','jaw0'),(2,'xyz1','target1'),(3,'gripper1','jaw1'))
    result={}
    def add(expr,role):
        for name in names(expr,ast.Load):
            result.setdefault(name,set()).add(role)
    for index,key,role in slots:
        value=call.args[index] if len(call.args)>index else kw.get(key)
        if value is None:
            continue
        if role.startswith('target'):
            if (isinstance(value,ast.Call) and isinstance(value.func,ast.Attribute)
                    and value.func.attr=='tolist' and not value.args):
                value=value.func.value
            if isinstance(value,(ast.List,ast.Tuple)) and len(value.elts)==3:
                for axis,expr in zip(('x','y','z'),value.elts):add(expr,role+'_'+axis)
            else:
                add(value,role+'_vector')
        else:
            add(value,role)
    for key,value in kw.items():
        if key not in {s[1] for s in slots}:
            add(value,'argument_'+key)
    return result


def extract(parent, site):
    code=statements(parent)
    roots,observations=checked_slice(code,site['recipes'])
    # First assignment order is invariant to renaming, unlike alphabetic order.
    order=[];definitions={}
    for i in site['recipes']:
        name=root_name(code[i].targets[0])
        if name not in order:order.append(name)
        definitions.setdefault(name,[]).append(i)
    if set(order)!=set(roots):raise ValueError('canonical root coverage differs')
    deps={};fields={};obs_ancestors={}
    for name in order:
        reads=set().union(*(names(code[i].value,ast.Load) for i in definitions[name]))
        deps[name]=[n for n in order if n in reads and n!=name]
        fields[name]={n.attr for i in definitions[name] for n in ast.walk(code[i].value)
                      if isinstance(n,ast.Attribute) and n.attr in FIELDS}
        obs_ancestors[name]={name} if observations[name] else set()
    # May-dependencies include all assignments in the slice; closure is finite.
    for _ in order:
        for name in order:
            for dep in deps[name]:
                fields[name]|=fields[dep]
                obs_ancestors[name]|=obs_ancestors[dep]
    roles=current_roles(code[site['statement']])
    descriptors=[]
    for name in order:
        suffix=set();alive=True
        for node in code[site['statement']+1:]:
            # A rebinding ends this value's direct lifetime. No alias inference.
            writes={root_name(n) for n in ast.walk(node)
                    if isinstance(n,(ast.Name,ast.Subscript,ast.Attribute)) and isinstance(n.ctx,ast.Store)}
            if name in writes:alive=False
            if alive and motion_calls(node):
                suffix.update(current_roles(node).get(name,set()))
        ops={type(n.op).__name__ for i in definitions[name] for n in ast.walk(code[i].value)
             if isinstance(n,(ast.BinOp,ast.UnaryOp,ast.BoolOp))}
        axes={n.slice.value for i in definitions[name] for n in ast.walk(code[i].value)
              if isinstance(n,ast.Subscript) and isinstance(n.slice,ast.Constant)
              and type(n.slice.value) is int and n.slice.value in (0,1,2)}
        last=definitions[name][-1]
        intervening=sum(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                and isinstance(n.func.value,ast.Name) and n.func.value.id=='robo' and n.func.attr in ACTUATE
                for n in ast.walk(node)) for node in code[last+1:site['statement']])
        descriptors.append({'observation_object':observations[name],
            'direct_field':direct_field(code[last]), 'origin_fields':sorted(fields[name]),
            'operators':sorted(ops),'coordinate_reads':sorted(axes),
            'dependencies':[order.index(n) for n in deps[name]],
            'observation_dependencies':[order.index(n) for n in order if n in obs_ancestors[name]],
            'current_roles':sorted(roles.get(name,set())), 'suffix_direct_roles':sorted(suffix),
            'intervening_motion_statements':intervening})
    return {'schema':'canonical-binding-context-v1','private_roots':order,'descriptors':descriptors,
        'single_arm_motion':site['method']=='move_to',
        'open_command':jaw_expression(motion_calls(code[site['statement']])[0]).value,
        'limitations':'Syntactic dependencies and direct uses, not inferred intent; suffix uses stop at rebinding.'}


def features(spec, before, fresh, *, step, horizon, scale, used=0):
    if set(before)!=set(spec['private_roots']) or set(fresh)!=set(before):
        raise ValueError('binding snapshot coverage differs')
    if not (isinstance(scale,(int,float)) and not isinstance(scale,bool) and math.isfinite(scale) and scale>0
            and isinstance(step,int) and not isinstance(step,bool) and 0<=step<=horizon
            and isinstance(horizon,int) and not isinstance(horizon,bool) and horizon>0
            and isinstance(used,int) and not isinstance(used,bool) and used>=0):
        raise ValueError('invalid public time, scale or update count')
    rows=[]
    for name,meta in zip(spec['private_roots'],spec['descriptors']):
        a,b=before[name],fresh[name]
        state=meta['observation_object']
        vector=isinstance(a,list) and isinstance(b,list) and len(a)==len(b)==3
        scalar=isinstance(a,(int,float)) and isinstance(b,(int,float)) and not isinstance(a,bool) and not isinstance(b,bool)
        if state:
            if not isinstance(a,dict) or not isinstance(b,dict):raise ValueError('observation snapshot required')
            kind='observation';delta=[]
        elif vector:
            if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) for v in a+b):raise ValueError('finite vector required')
            kind='vector3';delta=[(y-x)/scale for x,y in zip(a,b)]
        elif scalar:
            if not math.isfinite(a) or not math.isfinite(b):raise ValueError('finite scalar required')
            kind='scalar';delta=[(b-a)/scale]
        else:
            raise ValueError('unsupported binding value shape')
        observed=[spec['private_roots'][i] for i in meta['observation_dependencies']]
        rows.append({**meta,'kind':kind,'scaled_delta':delta,
            'scaled_delta_norm':math.sqrt(sum(v*v for v in delta)),
            'fresh_holding':[bool(fresh[n]['holding']) for n in observed],
            'observation_age_fractions':[max(0,step-before[n]['step'])/horizon for n in observed]})
    return {'bindings':rows,'context':{'remaining_fraction':max(0,horizon-step)/horizon,
        'updates_left':max(0,1-used),'single_arm_motion':spec['single_arm_motion'],
        'open_command':spec['open_command']}}
