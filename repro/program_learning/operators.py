"""Induce executable AST rewrite proposals from multiple before/after examples.

Structural anti-unification is not empirical acceptance: the resulting operator
is explicitly unvalidated until a learner tests applicability and regressions.
The operator stores a transformation, not a task name or a complete policy.
"""
from __future__ import annotations

import ast
import copy
import json

from .analysis import SESSION_NAMES
from .artifacts import digest, seal, verify_seal


def encode(node):
    if isinstance(node,ast.AST):
        return {'_type':type(node).__name__,**{k:encode(v) for k,v in ast.iter_fields(node)}}
    if isinstance(node,list):return [encode(x) for x in node]
    return node


def decode(value):
    if isinstance(value,dict):
        cls=getattr(ast,value['_type'],None)
        if not isinstance(cls,type) or not issubclass(cls,ast.AST):raise ValueError('unknown AST node')
        if set(value)-{'_type'}-set(cls._fields):raise ValueError('unknown AST field')
        return cls(**{k:decode(v) for k,v in value.items() if k!='_type'})
    if isinstance(value,list):return [decode(x) for x in value]
    return value


def sample_key(values):
    return json.dumps(values,sort_keys=True,separators=(',',':'),allow_nan=False)


def induce_template(examples):
    if len(examples)<2:
        raise ValueError('at least two independently verified patch examples are required for induction')
    if len({e['evidence_ref'] for e in examples})!=len(examples):
        raise ValueError('duplicate patch provenance')
    before=[encode(ast.parse(e['before'])) for e in examples]
    after=[encode(ast.parse(e['after'])) for e in examples]
    captures={};specs={};fresh={}

    def capture(values):
        key=sample_key(values)
        if key not in captures:
            name=f'role{len(captures)}'
            captures[key]=name
            specs[name]={'types':sorted({type(x).__name__ for x in values})}
        return {'$capture':captures[key]}

    def generalize(values,*,output=False,identifier=False):
        key=sample_key(values)
        if output and key in captures:return {'$capture':captures[key]}
        if identifier and not all(x in SESSION_NAMES for x in values):
            if not output:return capture(values)
            if key not in fresh:fresh[key]=f'fresh{len(fresh)}'
            return {'$fresh':fresh[key]}
        if all(isinstance(x,dict) for x in values):
            keys=set(values[0])
            if not all(set(x)==keys and x.get('_type')==values[0].get('_type') for x in values):
                if output:raise ValueError('replacement structure has no matching input role')
                return capture(values)
            return {k:generalize([x[k] for x in values],output=output,
                                identifier=values[0].get('_type')=='Name' and k=='id')
                    for k in values[0]}
        if all(isinstance(x,list) for x in values):
            if not all(len(x)==len(values[0]) for x in values):
                if output:raise ValueError('replacement sequence length is not shared')
                return capture(values)
            return [generalize([x[i] for x in values],output=output) for i in range(len(values[0]))]
        if all(x==values[0] and type(x) is type(values[0]) for x in values):
            return copy.deepcopy(values[0])
        if output:raise ValueError('output variation is neither shared nor grounded in input roles')
        return capture(values)

    pattern=generalize(before)
    replacement=generalize(after,output=True)
    # Require an actual nonempty statement pattern and a changed replacement.
    if not isinstance(pattern,dict) or pattern.get('_type')!='Module' or not pattern.get('body') or not isinstance(pattern['body'],list):
        raise ValueError('induction must preserve a concrete statement skeleton')
    if pattern==replacement:raise ValueError('examples contain no shared change')
    result=seal({'schema':'program-rewrite-template-v1','status':'unvalidated',
        'pattern':pattern,'replacement':replacement,'capture_specs':specs,
        'fresh_roles':sorted(fresh.values()),
        'evidence_refs':[e['evidence_ref'] for e in examples],
        'example_sha256':[digest(e) for e in examples],
        'limits':['Top-level contiguous statement matching only.',
            'No task/seed predicate is included in a structural template.',
            'Applicability conditions and regression evidence must be learned and validated separately.',
            'No physical-effect or semantic-equivalence guarantee from AST matching.']})
    # Reconstruct each supplied example under the inferred captures. Fresh
    # identifiers are hygienic, so compare alpha equivalence via bindings there.
    for e in examples:
        candidates=apply_template(e['before'],result)
        if not candidates:raise ValueError('induced template does not match its source example')
        # With no new local identifiers, reconstruction must be exact AST.
        if not fresh and encode(ast.parse(candidates[0]['code']))!=encode(ast.parse(e['after'])):
            raise ValueError('induced replacement does not reconstruct the patch')
    return result


def match(pattern,value,bindings):
    if isinstance(pattern,dict) and set(pattern)=={'$capture'}:
        role=pattern['$capture']
        if role in bindings:return bindings[role]==value
        bindings[role]=copy.deepcopy(value)
        return True
    if isinstance(pattern,dict):
        return isinstance(value,dict) and set(pattern)==set(value) and all(match(v,value[k],bindings) for k,v in pattern.items())
    if isinstance(pattern,list):
        return isinstance(value,list) and len(pattern)==len(value) and all(match(p,v,bindings) for p,v in zip(pattern,value))
    return type(pattern) is type(value) and pattern==value


def instantiate(template,bindings,fresh):
    if isinstance(template,dict):
        if set(template)=={'$capture'}:return copy.deepcopy(bindings[template['$capture']])
        if set(template)=={'$fresh'}:return fresh[template['$fresh']]
        return {k:instantiate(v,bindings,fresh) for k,v in template.items()}
    if isinstance(template,list):return [instantiate(x,bindings,fresh) for x in template]
    return copy.deepcopy(template)


def apply_template(code,operator):
    verify_seal(operator)
    if operator['schema']!='program-rewrite-template-v1':raise ValueError('unknown operator')
    tree=ast.parse(code);encoded=encode(tree)
    pattern=operator['pattern'];width=len(pattern['body'])
    used={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}
    fresh={}
    for role in operator['fresh_roles']:
        count=0
        while f'repair_{role}_{count}' in used:count+=1
        fresh[role]=f'repair_{role}_{count}';used.add(fresh[role])
    results=[]
    for start in range(len(tree.body)-width+1):
        section={**encoded,'body':encoded['body'][start:start+width]}
        bindings={}
        if not match(pattern,section,bindings):continue
        rewritten=instantiate(operator['replacement'],bindings,fresh)
        candidate={**encoded,'body':encoded['body'][:start]+rewritten['body']+encoded['body'][start+width:]}
        result=ast.fix_missing_locations(decode(candidate))
        compile(result,'<proposed-program-rewrite>','exec')
        results.append({'code':ast.unparse(result),'start_statement':start,
            'removed_statements':width,'inserted_statements':len(rewritten['body']),
            'bindings':bindings,'operator_sha256':operator['sha256'],
            'status':'requires_candidate_check_and_empirical_validation'})
    return results
