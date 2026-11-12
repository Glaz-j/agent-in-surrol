"""Physical skill interventions, structural changes and continual-task scores."""
from collections import Counter

from repro.program_learning.artifacts import read,digest
from repro.diagnosis_operator.learning import pair_value
from scripts.run_monitor_factorial import pair_check
from scripts.run_skill_structure_preflight import entries


def structural_profile(graphs):
    templates={};occurrences=Counter();programs={};statements=0
    for row in graphs:
        graph=row['graph'];program=row['program']
        for key,template in graph['templates'].items():
            if key in templates and template!=templates[key]:raise ValueError('template collision')
            templates[key]=template
        for site in graph['sites']:
            key=site['key'];occurrences[key]+=1;programs.setdefault(key,set()).add(program);statements+=len(site['source_statement_paths'])
    return {'programs':len(graphs),'unique_skills':len(templates),'static_invocations':sum(occurrences.values()),
        'represented_statements':statements,'cross_program_skills':sum(len(ps)>1 for ps in programs.values()),
        'reused_static_invocations':sum(max(0,n-1) for n in occurrences.values()),
        'canonical_definition_characters':sum(len(t['function']) for t in templates.values())}


def partition_change(before,after):
    """Compare sets of original AST statement paths, independent of skill names."""
    def groups(graph):return [set(tuple(p) for p in site['source_statement_paths']) for site in graph['sites']]
    a,b=groups(before),groups(after)
    return {'split_original_groups':sum(sum(bool(x&y) for y in b)>1 for x in a),
        'merged_new_groups':sum(sum(bool(x&y) for x in a)>1 for y in b),
        'changed_literal_parameterization':before['structure']['parameterize_literals']!=after['structure']['parameterize_literals'],
        'statement_coverage_preserved':set().union(*a)==set().union(*b)}


def select_invocations(events,cap=2):
    if type(cap) is not int or cap<1:raise ValueError('positive invocation budget')
    # First support for distinct canonical skills; no task/seed heuristics.
    candidates=[e for e in events if e['features'] is not None and e['version']==0]
    selected=[];skills=set()
    for event in candidates:
        if event['skill'] in skills:continue
        selected.append(event);skills.add(event['skill'])
        if len(selected)==cap:return selected
    for event in candidates:
        if event not in selected:selected.append(event)
        if len(selected)==cap:break
    return selected


def intervention_sample(root,control,probe,event,version,sample_id,cluster):
    value=pair_value(control,probe)
    if value is None:return None,'invalid_execution'
    pair_check(control['result'],probe['result'])
    a=(root/control['result_path']).parent;b=(root/probe['result_path']).parent
    reference=entries(a);observed=entries(b);index=event['index']
    if not 0<=index<len(reference) or reference[index]!=event:raise ValueError('selected entry not in reference')
    found=[e for e in observed if e['index']==index]
    if not found:return None,'unreached_invocation'
    if len(found)!=1:raise ValueError('duplicate intervention entry')
    expected={**event,'version':version}
    if found[0]!=expected:raise ValueError('intervention inputs or version differ')
    if observed[:index]!=reference[:index]:raise ValueError('pre-intervention skill path differs')
    left=read(a/'actions.json');right=read(b/'actions.json');step=event['step']
    if type(step) is not int or step<0:raise ValueError('observed step required')
    if left[:step]!=right[:step]:raise ValueError('pre-intervention physics differs')
    if not cluster or not sample_id:raise ValueError('independent scene evidence identifiers required')
    return {'id':sample_id,'cluster':cluster,'skill':event['skill'],'version':version,'features':event['features'],'value':value,
        'evidence_sha256':digest({'control':control['receipt'],'probe':probe['receipt'],'entry':event}),
        'outcome':str(int(control['result']['success']))+str(int(probe['result']['success']))},None


def continual_summary(stage_matrices):
    """Task-keyed evaluation banks must stay identical when measuring forgetting."""
    history={};rows=[]
    for stage,matrix in enumerate(stage_matrices):
        for task,cases in matrix.items():
            valid=sum(r['valid'] for r in cases.values());success=sum(bool(r['valid'] and r['result'] and r['result']['success']) for r in cases.values())
            row={'stage':stage,'task':task,'episodes':len(cases),'valid':valid,'successes':success,'regressions_since_first':None,'repairs_since_first':None}
            if task in history:
                old=history[task]
                if set(old)!=set(cases):raise ValueError('old-task scene bank changed')
                pairs=[(bool(old[k]['valid'] and old[k]['result'] and old[k]['result']['success']),bool(v['valid'] and v['result'] and v['result']['success'])) for k,v in cases.items()]
                row['regressions_since_first']=sum(a and not b for a,b in pairs);row['repairs_since_first']=sum(b and not a for a,b in pairs)
            else:history[task]=cases
            rows.append(row)
    return rows
