"""Extract parameterized skills while preserving native Python control flow.

Straight-line regions can split or merge inside cells, loops, conditionals and
source helpers. Control-flow nodes and unsupported lexical constructs remain in
their source scope. All newly bound names return explicitly to that scope.
"""
import ast
import copy
import json
import math

from repro.program_learning.analysis import python_cells,SESSION_NAMES,ACTUATE,OBSERVE
from repro.program_learning.artifacts import digest,seal,validate_program
from repro.program_learning.diagnosis import candidate_program
from repro.operator_learning.edits import rewrite_cells,validate_operator
from repro.repair.candidate import SCHEMA,validate_candidate
from .routing import validate_policy
from .runtime import prelude as routing_prelude,wrapper
from .versions import validate_skill_version

FEATURES={'move','grip','observe','release','next_move','next_grip','next_observe','next_release','length'}
PREDEFINED=set(SESSION_NAMES)|{'time','str','sorted','all','any','isinstance','Exception'}


def validate_structure(rule):
    if type(rule) is not dict or set(rule)!={'cut_expression','max_statements','parameterize_literals'}:raise ValueError('structure fields')
    if type(rule['max_statements']) is not int or not 1<=rule['max_statements']<=8:raise ValueError('skill width must be 1..8')
    if type(rule['parameterize_literals']) is not bool:raise ValueError('literal parameterization must be boolean')
    if not isinstance(rule['cut_expression'],str) or len(rule['cut_expression'])>1200:raise ValueError('cut expression size')
    tree=ast.parse(rule['cut_expression'],mode='eval')
    allowed=(ast.Expression,ast.Name,ast.Load,ast.Constant,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.IfExp,
        ast.Add,ast.Sub,ast.Mult,ast.USub,ast.UAdd,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
    if sum(1 for _ in ast.walk(tree))>100:raise ValueError('cut expression complexity')
    for node in ast.walk(tree):
        if not isinstance(node,allowed):raise ValueError('unsupported cut expression')
        if isinstance(node,ast.Name) and node.id not in FEATURES:raise ValueError('undeclared structure feature')
        if isinstance(node,ast.Constant) and (type(node.value) not in (bool,int,float) or not math.isfinite(node.value) or abs(node.value)>100):raise ValueError('invalid structure constant')
    return rule


def flags(nodes):
    result={'move':False,'grip':False,'observe':False,'release':False,'actuation_count':0}
    for node in nodes:
        for n in ast.walk(node):
            if not (isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='robo'):continue
            method=n.func.attr
            result['move']|=method in ACTUATE-{'set_gripper'}
            result['grip']|=method=='set_gripper';result['observe']|=method in OBSERVE
            result['actuation_count']+=int(method in ACTUATE)
            if method=='set_gripper':
                close=next((k.value for k in n.keywords if k.arg=='close'),n.args[0] if n.args else ast.Constant(True))
                result['release']|=isinstance(close,ast.Constant) and close.value is False
    return result


def should_cut(rule,left,right,length):
    a,b=flags([left]),flags([right]);features={k:a[k] for k in ('move','grip','observe','release')}
    features.update({f'next_{k}':b[k] for k in ('move','grip','observe','release')});features['length']=length
    value=eval(compile(ast.parse(rule['cut_expression'],mode='eval'),'<skill-structure>','eval'),{'__builtins__':{}},features)
    if type(value) not in (int,float,bool) or not math.isfinite(value):raise ValueError('invalid cut value')
    return value>0


def safe_statement(node):
    if not isinstance(node,(ast.Assign,ast.AugAssign,ast.Expr)):return False
    if any(isinstance(n,(ast.NamedExpr,ast.Lambda,ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp,ast.JoinedStr,ast.Starred,ast.Yield,ast.Await)) for n in ast.walk(node)):return False
    # Arbitrary source helper calls stay at their original level. Lifting them
    # could create apparent recursion through a shared higher-order template.
    if any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id not in PREDEFINED for n in ast.walk(node)):return False
    if any(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id in PREDEFINED for n in ast.walk(node)):return False
    return True


def normalize(nodes,parameterize,interface_scope='generic'):
    inputs=[];outputs=[];defined=set()
    for node in nodes:
        reads=[n.id for n in ast.walk(node) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Load)]
        if isinstance(node,ast.AugAssign) and isinstance(node.target,ast.Name):reads.insert(0,node.target.id)
        for name in reads:
            if name not in defined and name not in PREDEFINED and name not in inputs:inputs.append(name)
        for n in ast.walk(node):
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store):
                defined.add(n.id)
                if n.id not in outputs:outputs.append(n.id)
    mapping={name:f'arg{i}' for i,name in enumerate(inputs)}
    locals_=[name for name in outputs if name not in mapping]
    mapping.update({name:f'local{i}' for i,name in enumerate(locals_)})
    bindings=[ast.Name(id=name,ctx=ast.Load()) for name in inputs];arguments=[mapping[name] for name in inputs]
    class Canonical(ast.NodeTransformer):
        def visit_Name(self,node):return ast.copy_location(ast.Name(id=mapping.get(node.id,node.id),ctx=node.ctx),node)
        def visit_Constant(self,node):
            if parameterize and type(node.value) in (int,float,str):
                name=f'arg{len(arguments)}';arguments.append(name);bindings.append(copy.deepcopy(node))
                return ast.copy_location(ast.Name(id=name,ctx=ast.Load()),node)
            return node
    body=[Canonical().visit(copy.deepcopy(n)) for n in nodes]
    # Every output is assigned on this straight-line region's successful path.
    body.append(ast.Return(value=ast.Tuple(elts=[ast.Name(id=mapping[name],ctx=ast.Load()) for name in outputs],ctx=ast.Load())))
    function=ast.FunctionDef(name='skill_template',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=n) for n in arguments],kwonlyargs=[],kw_defaults=[],defaults=[]),body=body,decorator_list=[])
    function=ast.fix_missing_locations(function)
    canonical=ast.unparse(function);key=digest({'function':ast.dump(function,include_attributes=False),'outputs':len(outputs),'interface_scope':interface_scope})
    return {'key':key,'function':canonical,'arguments':arguments,'bindings':[ast.unparse(b) for b in bindings],
        'outputs':outputs,'output_count':len(outputs),'interface_scope':interface_scope,'flags':flags(nodes),'original_statements':len(nodes)}


def extract_cells(cells,rule,interface_scope='generic'):
    if interface_scope not in ('generic','psm','ecm'):raise ValueError('unknown public interface scope')
    validate_structure(rule);templates={};sites=[];barriers=[]
    for cell in cells:
        names=[]
        for n in ast.walk(ast.parse(cell['code'])):
            if isinstance(n,ast.Name):names.append(n.id)
            elif isinstance(n,ast.arg):names.append(n.arg)
            elif isinstance(n,(ast.FunctionDef,ast.ClassDef)):names.append(n.name)
            elif isinstance(n,ast.alias):names.append(n.asname or n.name)
        if any(n.startswith('sl_') for n in names):raise ValueError('skill runtime namespace collision')
    def region(nodes,path):
        rebuilt=[];pending=[];positions=[]
        def flush():
            if not pending:return
            if not flags(pending)['actuation_count']:
                rebuilt.extend(pending);pending.clear();positions.clear();return
            spec=normalize(pending,rule['parameterize_literals'],interface_scope)
            if len(spec['arguments'])>48:
                barriers.append({'path':path,'reason':'parameter_cap','statements':len(pending)})
                rebuilt.extend(pending);pending.clear();positions.clear();return
            key=spec['key'];definition={k:spec[k] for k in ('key','function','arguments','output_count','interface_scope','flags','original_statements')}
            if key in templates and templates[key]!=definition:raise ValueError('canonical skill collision')
            templates[key]=definition
            call=ast.Call(func=ast.Name(id='sl_call_'+key[:16],ctx=ast.Load()),args=[ast.parse(b,mode='eval').body for b in spec['bindings']],keywords=[])
            if spec['outputs']:
                node=ast.Assign(targets=[ast.Tuple(elts=[ast.Name(id=n,ctx=ast.Store()) for n in spec['outputs']],ctx=ast.Store())],value=call)
            else:node=ast.Expr(value=call)
            rebuilt.append(ast.fix_missing_locations(node))
            sites.append({'path':path,'key':key,'bindings':spec['bindings'],'outputs':spec['outputs'],
                'source_statement_paths':[path+[i] for i in positions],
                'source_ast_sha256':digest([ast.dump(n,include_attributes=False) for n in pending])})
            pending.clear();positions.clear()
        for i,node in enumerate(nodes):
            if safe_statement(node):
                if pending and (len(pending)>=rule['max_statements'] or should_cut(rule,pending[-1],node,len(pending))):flush()
                pending.append(copy.deepcopy(node));positions.append(i);continue
            flush();node=copy.deepcopy(node)
            # Preserve control-flow constructs, returns and scope boundaries.
            if isinstance(node,(ast.If,ast.For,ast.While,ast.FunctionDef)):
                shadows=(isinstance(node,ast.FunctionDef) and
                    (any(a.arg in PREDEFINED for a in [*node.args.posonlyargs,*node.args.args,*node.args.kwonlyargs]) or
                     any(isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.id in PREDEFINED for n in ast.walk(node))))
                if shadows:barriers.append({'path':path+[i],'reason':'shadowed_session_binding'})
                else:
                    node.body=region(node.body,path+[i,'body'])
                    if hasattr(node,'orelse'):node.orelse=region(node.orelse,path+[i,'orelse'])
            else:barriers.append({'path':path+[i],'reason':type(node).__name__})
            rebuilt.append(node)
        flush();return rebuilt
    changed=[]
    for i,cell in enumerate(cells):
        tree=ast.parse(cell['code']);tree.body=region(tree.body,[i]);tree=ast.fix_missing_locations(tree)
        changed.append({'title':cell['title'],'code':ast.unparse(tree)})
    return changed,{'templates':templates,'sites':sites,'barriers':barriers,'structure':rule,
        'static_calls':len(sites),'unique_skills':len(templates),'reused_calls':len(sites)-len(templates)}


def library(graph,versions,policy=None,ecm=False,horizon=50):
    policy=validate_policy(policy,len(versions))
    for op in versions:
        validate_skill_version(op) if op.get('kind')=='skill_body' else validate_operator(op,op['parents'])
    definitions=[];applications={}
    for key,spec in sorted(graph['templates'].items()):
        calls=[];applications[key]=[]
        for index,op in enumerate([None,*versions]):
            cells=[{'title':'skill','code':spec['function']}]
            if op and op.get('kind')=='skill_body':
                patches=[p for p in op['patches'] if p['skill']==key]
                if patches:
                    p=patches[0];validate_skill_version({**op,'patches':[p]},{key:spec})
                    replacement=ast.parse(spec['function']);replacement.body[0].body=ast.parse(p['body']).body
                    changed=[{'title':'skill','code':ast.unparse(ast.fix_missing_locations(replacement))}]
                    edits=[{'kind':'full_skill_body','skill':key,'patch_sha256':digest(p)}]
                else:changed,edits=cells,[]
            else:changed,edits=rewrite_cells(cells,op) if op else (cells,[])
            tree=ast.parse(changed[0]['code']);fn=tree.body[0];fn.name=f'sl_f_{key[:16]}_v{index}'
            definitions.append(ast.unparse(ast.fix_missing_locations(tree)))
            calls.append(fn.name+'('+', '.join(spec['arguments'])+')')
            applications[key].append({'version':index,'edits':edits})
        definitions.append(wrapper(key,spec,calls,policy))
    return routing_prelude(policy,ecm,horizon)+'\n\n'+'\n\n'.join(definitions),applications


def compile_skills(parent,structure,versions,ref,policy=None):
    bundle,_=validate_program(parent)
    if parent['kind']!='original':raise ValueError('skill compilation requires original source ancestry')
    cells=[{'title':f'source-{i}','code':c['code']} for i,c in enumerate(python_cells(parent['responses']))]
    ecm=parent['task'] in ('ECMReach','MisOrient','StaticTrack','ActiveTrack')
    changed,graph=extract_cells(cells,structure,'ecm' if ecm else 'psm')
    prelude,applications=library(graph,versions,policy,ecm,parent['max_episode_steps'])
    changed[0]['code']=prelude+'\n\n'+changed[0]['code']
    finish=None
    for response in parent['responses']:
        for call in response.get('tool_calls',[]):
            if call['function']['name']=='finish':finish=json.loads(call['function']['arguments'])
    if finish is None:raise ValueError('original finish missing')
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],'source_bundle_sha256':bundle['bundle_sha256'],
        'parent_policy_sha256':parent['source_policy_sha256'],'cells':changed,'finish':finish})
    return {'program':candidate_program(parent,candidate,ref),'graph':seal(graph),'version_applications':applications,
        'scope':'functional skill extraction on successful Python paths; exception-side partial namespace writes are not preserved and invalidate execution'}
