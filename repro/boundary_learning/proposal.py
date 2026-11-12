import copy
from repro.monitor_factorial.proposal import SYSTEM as PAIR_SYSTEM,TOOL as PAIR_TOOL
from repro.monitor_learning.compiler import validate_pair
from repro.program_learning.diagnosis import obj,TEXT
from .compiler import validate_rule

TOOL=copy.deepcopy(PAIR_TOOL)
TOOL['function']['name']='submit_boundary_pairs'
item=TOOL['function']['parameters']['properties']['pairs']['items']
item['properties']['boundary_rule']=obj({'priority_expression':TEXT,'max_new_boundaries':{'type':'integer','minimum':0,'maximum':12}})
item['required'].append('boundary_rule')
SYSTEM=PAIR_SYSTEM+'''
This experiment additionally learns WHEN a native source cell should end to permit inspection before continuation.
Each pair must include boundary_rule={priority_expression,max_new_boundaries}. The priority expression sees only
these static syntax features: move,grip,observe,both,release,compound,next_move,next_grip,next_observe,next_release,
next_compound,position,room. Booleans describe the top-level statement before or after a possible cut; position is
relative position in its source cell, room is remaining native cell capacity divided by 16. release means a
literal set_gripper(close=False). It is not an inferred physical release. A compound statement remains atomic.
The expression permits numbers, +,-,*, comparisons, boolean operations and conditional expressions; no calls,
attributes or indexing. Positive scores are ranked, ties use source order. At most max_new_boundaries cuts are
inserted and the source total stays at 15 cells including runtime, leaving one of the native 16 for online repair.
Every original cell boundary stays. Two candidates may differ only in their boundary rule.
The SAME rule is applied across programs. No task/seed/source identity is available. A zero cap changes no cells.
Rewrite no source statements merely to create a boundary. The compiler splits existing top-level statements,
retaining the same live Python namespace. A check can now run after a move before a later release in that cell.
Focus on actual missed interventions and costs, including unnecessary observations created by more boundaries.
The provided monitoring contract remains a PSM adaptation, not a reproduction of a complete external method.
'''


def validate_population(value,used_ids=()):
    if type(value) is not dict or set(value)!={'pairs'}:raise ValueError('population fields')
    if len(value['pairs'])!=2:raise ValueError('two pairs required')
    ids=[p['id'] for p in value['pairs']]
    if len(set(ids))!=2 or set(ids)&set(used_ids):raise ValueError('candidate ids repeated')
    base=[]
    for pair in value['pairs']:
        if 'boundary_rule' not in pair:raise ValueError('missing boundary rule')
        validate_rule(pair['boundary_rule']);base.append({k:v for k,v in pair.items() if k!='boundary_rule'})
        validate_pair(base[-1])
    if all(value['pairs'][0][k]==value['pairs'][1][k] for k in ('policy_rules','monitor_expression','repair_body','boundary_rule')):
        raise ValueError('identical functional candidates')
    return value
