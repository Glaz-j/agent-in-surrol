"""Compile a learned structural priority rule into native Python cell cuts.

Only top-level statement boundaries are admissible. Compound statements stay
atomic; no Python-stack/physics snapshot is used. All original cell boundaries
remain and the native 16-cell validation limit is unchanged.
"""
import ast
import copy
import math

from repro.monitor_evolution.checkpoints import compile_boundaries
from repro.program_learning.artifacts import digest,seal
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate,MAX_CELLS

NAMES={'move','grip','observe','both','next_move','next_grip','next_observe',
    'next_release','release','compound','next_compound','position','room'}
METHODS={'pl_move':'move','pl_grip':'grip','pl_observe':'observe','pl_both':'both'}


def validate_rule(rule):
    if type(rule) is not dict or set(rule)!={'priority_expression','max_new_boundaries'}:raise ValueError('boundary rule fields')
    if type(rule['max_new_boundaries']) is not int or not 0<=rule['max_new_boundaries']<=12:raise ValueError('boundary cap must be 0..12')
    if not isinstance(rule['priority_expression'],str) or len(rule['priority_expression'])>2000:raise ValueError('boundary expression size')
    tree=ast.parse(rule['priority_expression'],mode='eval')
    allowed=(ast.Expression,ast.Name,ast.Load,ast.Constant,ast.BinOp,ast.UnaryOp,ast.BoolOp,ast.Compare,ast.IfExp,
        ast.Add,ast.Sub,ast.Mult,ast.USub,ast.UAdd,ast.Not,ast.And,ast.Or,ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE)
    if sum(1 for _ in ast.walk(tree))>150:raise ValueError('boundary expression complexity')
    for n in ast.walk(tree):
        if not isinstance(n,allowed):raise ValueError('unsupported boundary operation')
        if isinstance(n,ast.Name) and n.id not in NAMES:raise ValueError('boundary feature outside declared static view')
        if isinstance(n,ast.Constant) and (type(n.value) not in (bool,int,float) or not math.isfinite(n.value) or abs(n.value)>1000):raise ValueError('invalid boundary constant')
    return rule


def priority(rule,features):
    validate_rule(rule)
    if set(features)!=NAMES:raise ValueError('boundary feature coverage')
    # The accepted AST has no calls, attributes, indexing, containers or exponentiation.
    value=eval(compile(ast.parse(rule['priority_expression'],mode='eval'),'<structural-boundary>','eval'),{'__builtins__':{}},features)
    if type(value) not in (bool,int,float) or not math.isfinite(value):raise ValueError('nonfinite boundary priority')
    return float(value)


def flags(statement):
    result={'move':False,'grip':False,'observe':False,'both':False,'release':False}
    for n in ast.walk(statement):
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in METHODS:
            result[METHODS[n.func.id]]=True
            if n.func.id=='pl_grip':
                close=next((k.value for k in n.keywords if k.arg=='close'),n.args[0] if n.args else ast.Constant(True))
                result['release']|=isinstance(close,ast.Constant) and close.value is False
    result['compound']=not isinstance(statement,(ast.Assign,ast.AnnAssign,ast.AugAssign,ast.Expr))
    return result


def strip_checkpoint(cell):
    tree=ast.parse(cell['code'])
    if not tree.body:raise ValueError('empty instrumented cell')
    last=tree.body[-1]
    if not (isinstance(last,ast.Expr) and isinstance(last.value,ast.Call) and isinstance(last.value.func,ast.Name) and last.value.func.id=='ev_snapshot'):
        raise ValueError('expected native checkpoint suffix')
    return tree.body[:-1]


def compile_layout(parent,pair,rule,ref):
    validate_rule(rule);base=compile_boundaries(parent,pair,ref)
    candidate=copy.deepcopy(base['program']['candidate']);cells=candidate['cells']
    statements=[strip_checkpoint(c) for c in cells[1:]];sites=[]
    # Reserve one validated cell for a future online local repair.
    room=MAX_CELLS-1-len(cells)
    if room<0:raise ValueError('original program exceeds native cell limit')
    for ci,nodes in enumerate(statements):
        for i in range(len(nodes)-1):
            left,right=flags(nodes[i]),flags(nodes[i+1])
            features={k:left[k] for k in ('move','grip','observe','both','release','compound')}
            features.update({f'next_{k}':right[k] for k in ('move','grip','observe','release','compound')})
            features.update(position=(i+1)/len(nodes),room=room/MAX_CELLS)
            # Only actual public-effect statements create candidate barriers.
            if not any(left[k] for k in ('move','grip','observe','both')):continue
            sites.append({'cell':ci,'after_statement':i,'features':features,'priority':priority(rule,features),
                'statement_sha256':digest(ast.dump(nodes[i],include_attributes=False))})
    selected=sorted((s for s in sites if s['priority']>0),key=lambda s:(-s['priority'],s['cell'],s['after_statement']))[:min(room,rule['max_new_boundaries'])]
    selected_ids={(s['cell'],s['after_statement']) for s in selected};new=[cells[0]];index=0
    for ci,nodes in enumerate(statements):
        pending=[]
        for si,node in enumerate(nodes):
            pending.append(node)
            if (ci,si) in selected_ids or si==len(nodes)-1:
                code=ast.unparse(ast.Module(body=pending,type_ignores=[]))+'\nev_snapshot('+str(index)+')'
                new.append({'title':f'boundary-{index}','code':code});index+=1;pending=[]
    # Verify statement order and contents independently of the selection heuristic.
    before=[ast.dump(n,include_attributes=False) for group in statements for n in group]
    after=[ast.dump(n,include_attributes=False) for c in new[1:] for n in strip_checkpoint(c)]
    if before!=after:raise ValueError('layout modified or reordered source statements')
    candidate['cells']=new;candidate.pop('candidate_sha256',None);candidate=validate_candidate(candidate)
    return {'program':candidate_program(parent,candidate,ref),'layout':seal({'schema':'learned-boundary-layout-v1',
        'rule':rule,'sites':sites,'selected':selected,'original_cells':len(cells),'compiled_cells':len(new),
        'statement_sequence_sha256':digest(before),'opaque_scope':'compound statements remain atomic; no cut inside loops/conditionals/helpers'}),
        'policy_edits':base['policy_edits']}
