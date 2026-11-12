"""Joint skill interventions to measure non-additive repair effects.

An assignment refers to a witnessed dynamic invocation and exact canonical
skill. A changed branch cannot silently apply a patch to a different skill.
These schedules are experiment instruments, not a learned deployment policy.
"""
import ast
import copy
import json

from repro.program_learning.artifacts import validate_program,digest
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA,validate_candidate
from repro.skill_learning.compiler import compile_skills


def validate_schedule(schedule,applications):
    if not isinstance(schedule,list) or not 1<=len(schedule)<=4:raise ValueError('one to four intervention sites')
    indices=set()
    for item in schedule:
        if not isinstance(item,dict) or set(item)!={'index','skill','version'}:raise ValueError('intervention fields')
        if type(item['index']) is not int or item['index']<0 or item['index'] in indices:raise ValueError('duplicate/invalid dynamic index')
        indices.add(item['index']);versions=applications.get(item['skill'])
        if versions is None:raise ValueError('unknown skill interface')
        if type(item['version']) is not int or not 1<=item['version']<len(versions):raise ValueError('unknown intervention version')
        if not versions[item['version']]['edits']:raise ValueError('identity intervention is not a repair experiment')
    return schedule


def instrument(code,schedule):
    tree=ast.parse(code);matches=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='sl_decide']
    if len(matches)!=1:raise ValueError('one observed dispatcher required')
    fn=matches[0]
    # The original fixed-v0 dispatcher acquires public state and logs its final
    # version. Insert assignment before that log, preserving cost accounting.
    index=next((i for i,n in enumerate(fn.body) if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call)
        and isinstance(n.value.func,ast.Name) and n.value.func.id=='print'),None)
    if index is None:raise ValueError('dispatcher entry log missing')
    source='''if index in sl_intervention_schedule:
    sl_item = sl_intervention_schedule[index]
    if sl_item['skill'] == skill:
        selected = sl_item['version']
'''
    fn.body[index:index]=ast.parse(source).body
    mapping={item['index']:{'skill':item['skill'],'version':item['version']} for item in schedule}
    tree.body.insert(0,ast.parse('sl_intervention_schedule = '+repr(mapping)).body[0])
    return ast.unparse(ast.fix_missing_locations(tree))


def compile_schedule(parent,structure,versions,ref,schedule):
    app=compile_skills(parent,structure,versions,ref,{'kind':'fixed','version':0})
    validate_schedule(schedule,app['version_applications'])
    cells=[{'title':f'joint-intervention-{i}','code':cell['code']} for i,cell in enumerate(python_cells(app['program']['responses']))]
    cells[0]['code']=instrument(cells[0]['code'],schedule)
    bundle,_=validate_program(parent)
    finish=next(json.loads(call['function']['arguments']) for response in parent['responses'] for call in response.get('tool_calls',[]) if call['function']['name']=='finish')
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],'source_bundle_sha256':bundle['bundle_sha256'],
        'parent_policy_sha256':parent['source_policy_sha256'],'cells':cells,'finish':finish})
    return {**app,'program':candidate_program(parent,candidate,ref),'joint_schedule':copy.deepcopy(schedule),
        'schedule_sha256':digest(schedule),'scope':'prospective full-program joint intervention; mismatched skill at a dynamic index retains version zero'}


def interaction_value(reference,left,right,joint):
    """All four cells must have observed, failure-inclusive utility values."""
    from repro.monitor_factorial.learning import reward
    from scripts.run_monitor_factorial import pair_check
    rows=(reference,left,right,joint)
    if any(not row['valid'] for row in rows):return None
    for row in rows[1:]:pair_check(reference['result'],row['result'])
    values=[reward(row) for row in rows]
    if any(value is None for value in values):return None
    r,a,b,ab=values
    return {'joint_gain':ab-r,'left_gain':a-r,'right_gain':b-r,'interaction':ab-a-b+r,
        'scope':'paired difference-in-differences in full task utility, conditional on the tested interventions and scene'}
