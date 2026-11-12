"""Compile learned call-expression rewrites without task or scene routing.

The pilot grammar supports call-expression edits, not arbitrary skill or
statement synthesis. Additional keyword arguments remain unchanged. Matching
is structural, never a proof of physical applicability or safe transfer.
"""
from __future__ import annotations

import ast
import copy
import json
import math
import re

import repro.code_as_action
from repro.repair.candidate import SCHEMA,validate_candidate
from repro.program_learning.analysis import python_cells,SESSION_NAMES
from repro.program_learning.artifacts import validate_program,digest,seal
from repro.program_learning.diagnosis import candidate_program

API={'move_to','move_to_both','set_gripper','home','roll_to','roll_by','cvc','track'}


def need(condition,message):
    if not condition:raise ValueError(message)


def captures(tree):
    return {n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and n.id.startswith('CAP_')}


def api_call(node):
    return (isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute)
        and isinstance(node.func.value,ast.Name) and node.func.value.id=='robo'
        and node.func.attr in API)


def validate_operator(value,known_parents=()):
    need(type(value) is dict and set(value)=={'id','origin','parents','rationale','failure_boundary','rules'},'operator fields')
    need(isinstance(value['id'],str) and re.fullmatch(r'[a-z][a-z0-9_]{0,39}',value['id']),'operator id')
    need(type(value['parents']) is list and len(set(value['parents']))==len(value['parents']), 'parent list')
    need(set(value['parents'])<=set(known_parents),'unknown parent')
    if value['origin']=='induction':need(not value['parents'],'induction has parents')
    elif value['origin']=='mutation':need(len(value['parents'])==1,'mutation needs one parent')
    elif value['origin']=='merge':need(len(value['parents'])>=2,'merge needs at least two parents')
    else:raise ValueError('unknown origin')
    need(all(type(value[k]) is str and value[k].strip() for k in ('rationale','failure_boundary')),'missing rationale/boundary')
    need(type(value['rules']) is list and 1<=len(value['rules'])<=4,'one to four rules')
    for rule in value['rules']:
        need(type(rule) is dict and set(rule)=={'before','after','selection','capture_types'},'rule fields')
        need(rule['selection'] in ('first','last','all'),'unknown match selector')
        before=ast.parse(rule['before'],mode='eval').body;after=ast.parse(rule['after'],mode='eval').body
        need(api_call(before) and api_call(after) and ast.dump(before.func)==ast.dump(after.func),'same public robot call required')
        need(not any(isinstance(n,(ast.NamedExpr,ast.Lambda,ast.Await,ast.Yield)) for n in ast.walk(after)),'unsupported expression')
        need(all(k.arg for k in before.keywords+after.keywords),'no expanded keyword arguments')
        need(len({k.arg for k in before.keywords})==len(before.keywords),'duplicate pattern keyword')
        need(len({k.arg for k in after.keywords})==len(after.keywords),'duplicate replacement keyword')
        need({k.arg for k in before.keywords}<={k.arg for k in after.keywords},'replacement cannot silently drop matched keywords')
        names=captures(before)
        need(names and captures(after)<=names,'replacement contains unbound capture or pattern has none')
        need(type(rule['capture_types']) is dict and set(rule['capture_types'])==names,'capture predicates must cover every role')
        need(all(v in ('expression','pure_expression','number','name') for v in rule['capture_types'].values()),'unsupported capture predicate')
        need(all(n.id in names or n.id in SESSION_NAMES for n in ast.walk(after) if isinstance(n,ast.Name)), 'replacement refers to an unbound local name')
        need(not any(isinstance(n,ast.Attribute) and (n.attr=='task' or n.attr.startswith('_')) for n in ast.walk(after)),'identity/private attribute')
        need(ast.dump(before)!=ast.dump(after),'unchanged rule')
    return seal({'schema':'learned-call-operator-v1','operator':value,
        'scope':'structural call rewrites; runtime guards must be expressed in replacement code',
        'status':'unvalidated'})


def predicate(node,kind):
    if kind=='expression':return isinstance(node,ast.expr)
    if kind=='name':return isinstance(node,ast.Name)
    if kind=='number':return isinstance(node,ast.Constant) and type(node.value) in (float,int) and math.isfinite(node.value)
    return isinstance(node,ast.expr) and not any(isinstance(n,(ast.Call,ast.NamedExpr,ast.Lambda,ast.Await)) for n in ast.walk(node))


def match(pattern,node,bindings,types):
    if isinstance(pattern,ast.Name) and pattern.id.startswith('CAP_'):
        if not predicate(node,types[pattern.id]):return False
        if pattern.id in bindings:return ast.dump(bindings[pattern.id])==ast.dump(node)
        bindings[pattern.id]=copy.deepcopy(node);return True
    if type(pattern) is not type(node):return False
    if isinstance(pattern,ast.AST):
        return all(match(value,getattr(node,key),bindings,types) for key,value in ast.iter_fields(pattern))
    if isinstance(pattern,list):return len(pattern)==len(node) and all(match(p,n,bindings,types) for p,n in zip(pattern,node))
    return pattern==node


def match_call(pattern,node,types):
    if not api_call(node) or ast.dump(pattern.func)!=ast.dump(node.func):return None
    if any(k.arg is None for k in node.keywords):return None
    bindings={}
    if not match(pattern.args,node.args,bindings,types):return None
    keywords={k.arg:k.value for k in node.keywords}
    if not all(k.arg in keywords and match(k.value,keywords[k.arg],bindings,types) for k in pattern.keywords):return None
    return bindings


class Substitute(ast.NodeTransformer):
    def __init__(self,bindings):self.bindings=bindings
    def visit_Name(self,node):
        return ast.copy_location(copy.deepcopy(self.bindings[node.id]),node) if node.id in self.bindings else node


def rewrite_cells(cells,operator):
    """Apply rules in sequence. Each rule matches a fixed pre-rule AST snapshot.

    first/last means lexical cell/line/column order, not execution order. A
    lexical match inside a helper/loop may execute repeatedly; the native code
    and simulator decide that behavior. No code is executed during matching.
    """
    trees=[ast.parse(c['code']) for c in cells];edits=[]
    for ri,rule in enumerate(operator['rules']):
        pattern=ast.parse(rule['before'],mode='eval').body
        replacement=ast.parse(rule['after'],mode='eval').body
        matches=[]
        for ci,tree in enumerate(trees):
            for node in ast.walk(tree):
                bindings=match_call(pattern,node,rule['capture_types'])
                if bindings is not None:matches.append((ci,node,bindings))
        matches.sort(key=lambda item:(item[0],item[1].lineno,item[1].col_offset))
        selected=matches[:1] if rule['selection']=='first' else matches[-1:] if rule['selection']=='last' else matches
        replacements={}
        for ci,node,bindings in selected:
            target=Substitute(bindings).visit(copy.deepcopy(replacement))
            # Preserve unmentioned keyword expressions in their original order.
            changed={k.arg:k for k in target.keywords}
            target.keywords=[copy.deepcopy(changed.get(k.arg,k)) for k in node.keywords]
            present={k.arg for k in node.keywords}
            target.keywords.extend(copy.deepcopy(k) for k in changed.values() if k.arg not in present)
            target=ast.copy_location(target,node)
            replacements[id(node)]=target
            edits.append({'rule':ri,'cell':ci,'line':node.lineno,'column':node.col_offset,
                'before':ast.unparse(node),'after':ast.unparse(target),
                'bindings':{k:ast.unparse(v) for k,v in bindings.items()}})
        class Replace(ast.NodeTransformer):
            def visit_Call(self,node):
                # Reject overlapping matches rather than silently losing edits.
                if id(node) in replacements:
                    need(not any(id(n) in replacements for n in ast.walk(node) if n is not node),'overlapping rewrite matches')
                    return replacements[id(node)]
                return self.generic_visit(node)
        trees=[ast.fix_missing_locations(Replace().visit(tree)) for tree in trees]
        for tree in trees:compile(tree,'<learned-call-operator>','exec')
    return [{'title':c['title'],'code':ast.unparse(t)} for c,t in zip(cells,trees)],edits


def apply_operator(parent,operator,proposal_ref):
    bundle,_=validate_program(parent)
    need(parent['kind']=='original','pilot applies to original programs')
    cells=[{'title':f'cell-{i}','code':c['code']} for i,c in enumerate(python_cells(parent['responses']))]
    changed,edits=rewrite_cells(cells,operator)
    if not edits:return {'status':'no_match','program':parent,'edits':[]}
    finish=None
    for response in parent['responses']:
        for call in response.get('tool_calls',[]):
            if call['function']['name']=='finish':finish=json.loads(call['function']['arguments'])
    need(finish is not None,'source has no finish')
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],
        'source_bundle_sha256':bundle['bundle_sha256'],'parent_policy_sha256':parent['source_policy_sha256'],
        'cells':changed,'finish':finish})
    return {'status':'applied','program':candidate_program(parent,candidate,proposal_ref),'edits':edits,
        'operator_content_sha256':digest(operator)}
