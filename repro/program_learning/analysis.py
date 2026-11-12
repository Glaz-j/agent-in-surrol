"""Conservative code-dependency evidence, not a causal or physical proof.

Cells are never executed or rewritten by this analyzer. Compound statements
stay atomic, and unknown side effects create ordering barriers. Alpha-normalized
keys expose possible reuse without depending on the author's variable names.
"""
from __future__ import annotations

import ast
import copy
import json

from .artifacts import digest

PURE_ROOTS = frozenset({'np','numpy','math'})
SESSION_NAMES = PURE_ROOTS | {'robo','print','len','range','min','max','abs','float','int','bool','list','tuple','dict','enumerate','zip','sum','round','log','display'}
OBSERVE = frozenset({'state','look','image','show','artifact'})
ACTUATE = frozenset({'move_to','move_to_both','set_gripper','home','roll_to','roll_by','cvc','track'})


def python_cells(responses):
    cells=[]
    for ri,response in enumerate(responses):
        for ti,call in enumerate(response.get('tool_calls',[])):
            function=call.get('function',{})
            if function.get('name')=='python':
                payload=json.loads(function['arguments'])
                if set(payload)!={'code'} or not isinstance(payload['code'],str):
                    raise ValueError('unsupported Python-cell envelope')
                ast.parse(payload['code'])
                cells.append({'response_index':ri,'tool_index':ti,'code':payload['code']})
    return cells


def root_name(node):
    while isinstance(node,(ast.Attribute,ast.Subscript)):
        node=node.value
    return node.id if isinstance(node,ast.Name) else None


def names(node,context):
    return {n.id for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,context)}


class Alpha(ast.NodeTransformer):
    def __init__(self,mapping):self.mapping=mapping
    def visit_Name(self,node):
        return ast.copy_location(ast.Name(id=self.mapping.get(node.id,node.id),ctx=node.ctx),node)


def analyze(responses):
    cells=python_cells(responses)
    parsed=[(c,ast.parse(c['code'])) for c in cells]
    assigned=[]
    for _,tree in parsed:
        for node in ast.walk(tree):
            if isinstance(node,ast.Name) and isinstance(node.ctx,ast.Store) and node.id not in assigned:
                assigned.append(node.id)
    mapping={name:f'v{i}' for i,name in enumerate(assigned) if name not in SESSION_NAMES}
    nodes=[];edges=set();writers={};readers={};last_effect=None;last_barrier=None
    for cell,tree in parsed:
        for statement in tree.body:
            index=len(nodes)
            read_names=names(statement,ast.Load)
            write_names=names(statement,(ast.Store,ast.Del))
            # Attribute/subscript writes mutate the root even without rebinding it.
            for n in ast.walk(statement):
                if isinstance(n,(ast.Attribute,ast.Subscript)) and isinstance(n.ctx,(ast.Store,ast.Del)):
                    if root_name(n):write_names.add(root_name(n))
            if isinstance(statement,ast.AugAssign):read_names |= write_names
            calls=[];opaque=False
            if any(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Lambda,
                                ast.Try,ast.With,ast.Global,ast.Nonlocal,ast.Yield,ast.Await))
                   for n in ast.walk(statement)):
                opaque=True
            for n in ast.walk(statement):
                if not isinstance(n,ast.Call):continue
                root=root_name(n.func)
                if isinstance(n.func,ast.Attribute) and root=='robo':
                    method=n.func.attr
                    kind='observe' if method in OBSERVE else 'actuate' if method in ACTUATE else 'unknown'
                    calls.append({'method':method,'kind':kind,'line':n.lineno,
                        'arguments':ast.unparse(n)})
                    opaque |= kind=='unknown'
                elif root not in PURE_ROOTS and not (isinstance(n.func,ast.Name) and n.func.id in SESSION_NAMES):
                    # Includes methods of potentially mutable aliases and user helpers.
                    opaque=True
            if isinstance(statement,(ast.Import,ast.ImportFrom)):
                for alias in statement.names:
                    write_names.add(alias.asname or alias.name.split('.')[0])
                opaque=True
            # Aliasing the robot or a mutable user object makes automated
            # rewrites conservative; it does not prevent native replay.
            if isinstance(statement,(ast.Assign,ast.AnnAssign)):
                value=statement.value
                if isinstance(value,ast.Name) and value.id not in PURE_ROOTS:
                    opaque=True
            for name in read_names:
                if name in writers:edges.add((writers[name],index,'read_after_write',name))
                readers.setdefault(name,set()).add(index)
            for name in write_names:
                if name in writers:edges.add((writers[name],index,'write_after_write',name))
                for reader in readers.get(name,set()):
                    if reader!=index:edges.add((reader,index,'write_after_read',name))
                writers[name]=index;readers[name]=set()
            if calls:
                if last_effect is not None:edges.add((last_effect,index,'robot_effect_order','robo'))
                last_effect=index
            if last_barrier is not None:edges.add((last_barrier,index,'opaque_order','*'))
            if opaque:
                for earlier in range(index):edges.add((earlier,index,'opaque_order','*'))
                last_barrier=index
            canonical=ast.dump(Alpha(mapping).visit(copy.deepcopy(statement)),include_attributes=False)
            nodes.append({'id':index,'response_index':cell['response_index'],
                'tool_index':cell['tool_index'],'line':statement.lineno,
                'end_line':statement.end_lineno,'code':ast.unparse(statement),
                'reads':sorted(read_names),'writes':sorted(write_names),'calls':calls,
                'opaque':opaque,'compound':not isinstance(statement,(ast.Assign,ast.AnnAssign,ast.AugAssign,ast.Expr)),
                'alpha_sha256':digest(canonical)})
    return {'schema':'program-dependency-evidence-v1','nodes':nodes,
        'edges':[{'producer':a,'consumer':b,'kind':kind,'symbol':name} for a,b,kind,name in sorted(edges)],
        'normalization':mapping,'response_sha256':digest(responses),
        'limitations':['Syntactic may-dependencies, not identified causal effects.',
            'Compound statements remain atomic; helper scopes and dynamic alias effects are opaque.',
            'No task/seed names or rollout outcomes are used to choose skill boundaries here.']}
