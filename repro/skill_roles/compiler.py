"""Lift whole call arguments into shared public-API role interfaces.

Expressions are evaluated once, in source order, at their original call site.
Only documented native robot methods with literal defaults are supported.
This is an atomic representation foundation, not learned hierarchical structure.
The native session must keep its robot binding and method implementation stable.
"""
import ast
import copy
import json
from pathlib import Path

from repro.program_learning.analysis import ACTUATE,python_cells
from repro.program_learning.artifacts import digest,seal,sha,validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA,validate_candidate
from repro.skill_learning.compiler import library,flags

ROOT=Path(__file__).resolve().parents[2]
ADAPTERS={'psm':('repro/code_as_action/surrol_adapter.py','SurrolRobot'),
          'ecm':('repro/code_as_action/surrol_ecm_adapter.py','EcmRobot')}


def signatures(scope):
    path,classname=ADAPTERS[scope]
    tree=ast.parse((ROOT/path).read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==classname)
    result={}
    for fn in cls.body:
        if not isinstance(fn,ast.FunctionDef) or fn.name not in ACTUATE:continue
        a=fn.args
        if a.posonlyargs or a.vararg or a.kwarg:continue
        positional=[n.arg for n in a.args][1:]
        defaults=dict(zip(positional[len(positional)-len(a.defaults):],a.defaults)) if a.defaults else {}
        defaults.update({n.arg:d for n,d in zip(a.kwonlyargs,a.kw_defaults) if d is not None})
        # Mutable or computed defaults require different aliasing semantics.
        if any(type(ast.literal_eval(v)) not in (type(None),bool,int,float,str) for v in defaults.values()):continue
        result[fn.name]={'positional':positional,'roles':positional+[n.arg for n in a.kwonlyargs],
                         'defaults':{k:ast.unparse(v) for k,v in defaults.items()}}
    return result


def extract_cells(cells,scope):
    signatures_=signatures(scope);templates={};sites=[];barriers=[]
    trees=[ast.parse(c['code']) for c in cells]
    for tree in trees:
        for n in ast.walk(tree):
            name=n.id if isinstance(n,ast.Name) else n.arg if isinstance(n,ast.arg) else n.name if isinstance(n,(ast.FunctionDef,ast.ClassDef)) else None
            if name and name.startswith('sl_'):raise ValueError('skill runtime namespace collision')
            if name=='robo' and (isinstance(n,ast.arg) or isinstance(n,ast.Name) and not isinstance(n.ctx,ast.Load) or isinstance(n,(ast.FunctionDef,ast.ClassDef))):
                raise ValueError('robot binding is shadowed')
            if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='robo' and not isinstance(n.ctx,ast.Load):
                raise ValueError('robot method mutation')
            if isinstance(n,ast.alias) and (n.asname or n.name).split('.')[0] in ('robo',):raise ValueError('robot import rebinding')

    class Lift(ast.NodeTransformer):
        def __init__(self,cell):self.cell=cell
        def visit_Call(self,node):
            direct=(isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name) and node.func.value.id=='robo')
            if not direct or node.func.attr not in signatures_:return self.generic_visit(node)
            sig=signatures_[node.func.attr];roles=sig['roles'];provided=[];reason=None
            if any(isinstance(a,ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):reason='expanded_arguments'
            elif len(node.args)>len(sig['positional']):reason='too_many_positional_arguments'
            else:
                provided=list(zip(sig['positional'],node.args))+[(k.arg,k.value) for k in node.keywords]
                names=[name for name,_ in provided]
                if len(set(names))!=len(names) or any(name not in roles for name in names):reason='invalid_argument_binding'
                elif set(roles)-set(names)-set(sig['defaults']):reason='missing_required_argument'
            location=[self.cell,node.lineno,node.col_offset]
            if reason:
                barriers.append({'path':location,'reason':reason});return node
            arguments=[f'arg{i}' for i in range(len(roles))]
            role_args=dict(zip(roles,arguments))
            body_call=ast.Call(func=copy.deepcopy(node.func),args=[],keywords=[ast.keyword(arg=r,value=ast.Name(id=role_args[r],ctx=ast.Load())) for r in roles])
            fn=ast.FunctionDef(name='skill_template',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=a) for a in arguments],kwonlyargs=[],kw_defaults=[],defaults=[]),
                body=[ast.Return(value=ast.Tuple(elts=[body_call],ctx=ast.Load()))],decorator_list=[])
            fn=ast.fix_missing_locations(fn)
            key=digest({'kind':'public_api_roles_v1','scope':scope,'method':node.func.attr,'signature':sig,'function':ast.dump(fn,include_attributes=False)})
            templates[key]={'key':key,'function':ast.unparse(fn),'arguments':arguments,'output_count':1,'interface_scope':scope,
                'flags':flags(fn.body),'original_statements':1,'method':node.func.attr,'argument_roles':roles,'signature':sig}
            # Python evaluates positional arguments before keywords; keep that
            # order in the wrapper keywords, regardless of canonical role order.
            bound=[ast.keyword(arg=role_args[name],value=self.visit(value)) for name,value in provided]
            present={name for name,_ in provided}
            bound.extend(ast.keyword(arg=role_args[r],value=ast.parse(sig['defaults'][r],mode='eval').body) for r in roles if r not in present)
            call=ast.Call(func=ast.Name(id='sl_call_'+key[:16],ctx=ast.Load()),args=[],keywords=bound)
            sites.append({'path':location,'key':key,'bindings':{k.arg:ast.unparse(k.value) for k in bound},'outputs':[],
                          'source_statement_paths':[location],'source_ast_sha256':digest(ast.dump(node,include_attributes=False))})
            return ast.copy_location(ast.Subscript(value=call,slice=ast.Constant(0),ctx=ast.Load()),node)

    changed=[{'title':cell['title'],'code':ast.unparse(ast.fix_missing_locations(Lift(i).visit(tree)))} for i,(cell,tree) in enumerate(zip(cells,trees))]
    path,_=ADAPTERS[scope]
    return changed,{'templates':templates,'sites':sites,'barriers':barriers,'static_calls':len(sites),'unique_skills':len(templates),
        'reused_calls':len(sites)-len(templates),'structure':{'kind':'atomic_public_api_roles_v1'},
        'adapter':{'path':path,'sha256':sha(ROOT/path)},'scope':'atomic API roles; structural learning remains a separate mechanism'}


def compile_roles(parent,versions,ref,policy=None):
    bundle,_=validate_program(parent)
    if parent['kind']!='original':raise ValueError('original source ancestry required')
    ecm=parent['task'] in ('ECMReach','MisOrient','StaticTrack','ActiveTrack')
    cells=[{'title':f'source-{i}','code':c['code']} for i,c in enumerate(python_cells(parent['responses']))]
    changed,graph=extract_cells(cells,'ecm' if ecm else 'psm')
    prelude,applications=library(graph,versions,policy,ecm,parent['max_episode_steps'])
    changed[0]['code']=prelude+'\n\n'+changed[0]['code']
    finish=next(json.loads(c['function']['arguments']) for r in parent['responses'] for c in r.get('tool_calls',[]) if c['function']['name']=='finish')
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],'source_bundle_sha256':bundle['bundle_sha256'],
        'parent_policy_sha256':parent['source_policy_sha256'],'cells':changed,'finish':finish})
    return {'program':candidate_program(parent,candidate,ref),'graph':seal(graph),'version_applications':applications,
        'scope':'stable native API methods; atomic role matching is not proof of version applicability or learned abstraction'}
