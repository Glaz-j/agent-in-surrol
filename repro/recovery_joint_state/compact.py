"""Lossless event joining without duplicating binding snapshots in stdout."""
import ast
import copy
import json

from repro.program_learning.artifacts import read
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import validate_candidate
from repro.recovery_joint_state.compiler import application as original_application
from repro.recovery_joint_state.study import logged as original_logged


def application(parent, base, ref, **kwargs):
    app=original_application(parent,base,ref,**kwargs)
    candidate=copy.deepcopy(app['program']['candidate'])
    changed=0
    for cell in candidate['cells'][1:]:
        tree=ast.parse(cell['code'])
        for node in tree.body:
            if not (isinstance(node,ast.Expr) and isinstance(node.value,ast.Call)
                    and isinstance(node.value.func,ast.Name) and node.value.func.id=='print'
                    and len(node.value.args)==1):continue
            text=node.value.args[0]
            if not (isinstance(text,ast.BinOp) and isinstance(text.op,ast.Add)
                    and isinstance(text.left,ast.Constant) and text.left.value=='JOINT_STATE_SITE '):continue
            dump=text.right
            if not (isinstance(dump,ast.Call) and isinstance(dump.args[0],ast.Dict)):
                raise ValueError('unexpected joint log structure')
            payload=dump.args[0]
            keys=[k.value for k in payload.keys]
            if set(keys)!={'statement','checkpoint','step','repair_invocations_before','before','fresh'}:
                raise ValueError('joint event contract changed')
            kept=[(k,v) for k,v in zip(payload.keys,payload.values) if k.value not in ('before','fresh')]
            payload.keys=[k for k,v in kept];payload.values=[v for k,v in kept]
            changed+=1
        cell['code']=ast.unparse(ast.fix_missing_locations(tree))
    if changed!=len(app['memory_interventions']['blocks']):raise ValueError('incomplete compact-log conversion')
    candidate.pop('candidate_sha256',None)
    app['program']=candidate_program(parent,validate_candidate(candidate),ref)
    app['joint_state_probe']['logging']='compact pre-commit metadata joined to the immediately following complete binding snapshot'
    return app


def logged(directory,prefix):
    messages=read(directory/'native_runtime/messages.json')
    # Native _trim retains head/tail and an omission marker. Never infer omitted
    # records or accept a complete-looking suffix after omitted interventions.
    stdout=[json.loads(m['content']).get('stdout','') for m in messages if m.get('role')=='tool']
    if any(' chars omitted] ...' in s for s in stdout):
        raise ValueError('native stdout omitted event evidence')
    if prefix!='JOINT_STATE_SITE':return original_logged(directory,prefix)
    result=[];seen=set();pending=None
    for text in stdout:
        for line in text.splitlines():
            if line.startswith('JOINT_STATE_SITE '):
                if pending is not None:raise ValueError('unpaired pre-commit metadata')
                pending=json.loads(line.split(' ',1)[1])
                if set(pending)!={'statement','checkpoint','step','repair_invocations_before'}:
                    raise ValueError('compact metadata fields differ')
                if pending['statement'] in seen:raise ValueError('duplicate source boundary')
            elif line.startswith('MEMORY_PATCH_EVENT '):
                event=json.loads(line.split(' ',1)[1])
                if pending is None or pending['statement']!=event['statement']:
                    raise ValueError('binding snapshot lacks its preceding metadata')
                if not {'before','fresh','after','selected_roots'}<=set(event):raise ValueError('incomplete binding snapshot')
                result.append({**pending,'before':event['before'],'fresh':event['fresh']})
                seen.add(pending['statement']);pending=None
        if pending is not None:raise ValueError('pre-commit metadata has no same-cell snapshot')
    return result
