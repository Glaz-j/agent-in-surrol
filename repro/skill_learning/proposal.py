"""Astra interfaces for structure search and full executable skill versions.

Structure proposals precede body proposals: exact canonical argument/return
interfaces are supplied to the second request. No hidden repair of submissions.
"""
import ast
import re

from repro.program_learning.diagnosis import obj,TEXT
from repro.program_learning.artifacts import digest
from .compiler import validate_structure,compile_skills
from .versions import validate_skill_version

RULE=obj({'cut_expression':TEXT,'max_statements':{'type':'integer','minimum':1,'maximum':8},'parameterize_literals':{'type':'boolean'}})
STRUCTURE_TOOL={'type':'function','function':{'name':'propose_skill_structures','description':'Two generic executable skill partitions, with evidence-based rationales.',
    'parameters':obj({'structures':{'type':'array','minItems':2,'maxItems':2,'items':obj({'id':TEXT,'structure':RULE,'rationale':TEXT,'expected_tradeoff':TEXT})}})}}
PATCH=obj({'skill':TEXT,'arguments':{'type':'array','items':{'type':'string'}},'output_count':{'type':'integer','minimum':0,'maximum':48},'body':TEXT})
VERSION=obj({'kind':{'type':'string','enum':['skill_body']},'id':TEXT,'parents':{'type':'array','items':{'type':'string'}},'rationale':TEXT,'failure_boundary':TEXT,
    'patches':{'type':'array','minItems':1,'maxItems':4,'items':PATCH}})
VERSION_TOOL={'type':'function','function':{'name':'propose_skill_versions','description':'Two retained executable alternatives for the supplied canonical skills.',
    'parameters':obj({'versions':{'type':'array','minItems':2,'maxItems':2,'items':VERSION}})}}

STRUCTURE_SYSTEM='''Search the organization of executable robot programs from public execution and repair evidence.
Return exactly two distinct skill structures. IDs must match [a-z][a-z0-9_]{0,39}, and cannot repeat supplied previous IDs.
The compiler groups safe consecutive Python statements that contain robot actuation; existing control flow remains outside.
max_statements is 1..8. parameterize_literals true replaces numeric/string literals by arguments, permitting reuse across bindings.
cut_expression is a finite numeric/bool expression; cut after the left statement if positive. Available names are move, grip,
observe, release (left statement flags), next_move, next_grip, next_observe, next_release, and length (current block length).
Allowed expression syntax: and/or/not, comparisons, +,-,*, conditional expressions, numbers of magnitude <=100, booleans.
The expression is at most 1200 characters and 100 AST nodes. All calls (including min/max) and division are unavailable.
No calls, attribute access, identifiers of tasks, source programs, seeds or scenarios. Describe hypothesized split/merge,
reuse and repair-locality effects. Use actual previous failures/regressions and cost feedback if present. Compiler success
does not establish behavioral benefit. Original robot API/horizon and independent task outcome remain unchanged.
Avoid merging merely to reduce source length: skill boundaries must support reusable, locally modifiable behavior.
'''

VERSION_SYSTEM='''Propose exactly two competing FULL PYTHON SKILL BODY versions against the supplied canonical template library.
Each version has kind skill_body, a fresh ID matching [a-z][a-z0-9_]{0,39}, known parent version IDs (empty for new induction),
a rationale, explicit failure_boundary, and 1..4 patches. Each patch uses an exact supplied 64-character skill key, exact
ordered arg0..argN arguments, and exact output_count. body is Python statements for the function body, <=14000 characters.
Finish with an explicit tuple return. Every return at this function's level has exactly output_count elements (return () if zero).
You may add public observations, loops, conditionals, helpers, checks and actions; preserve the meaning of the returned variables.
Variables from the source program are unavailable: use only canonical arguments, locals you assign, and the documented native
session names (robo, np, math and permitted builtins). No imports, global/nonlocal, classes, async/yield, private attributes,
runtime sl_ names, task identity, seed/scenario access, simulator state access, reset or evaluator manipulation.
At least one body must actually change. Distinct versions must differ in executable patch content, not just wording.
Use observed regressions and role relationships; never copy trace coordinates. Retain alternatives for conflicting conditions.
The complete source program is executed from its initial state for every probe; a simulator snapshot is not Python restoration.
State queries and failed attempts are charged. A successful skill invocation does not establish whole-task success.
No evaluation outcomes are available. Treat prior evidence as observations, not a universal guarantee.
'''


def validate_structures(value,parents,previous_ids=()):
    if type(value) is not dict or set(value)!={'structures'} or type(value['structures']) is not list or len(value['structures'])!=2:raise ValueError('two structure proposals required')
    seen=set();rules=set()
    for entry in value['structures']:
        if set(entry)!={'id','structure','rationale','expected_tradeoff'}:raise ValueError('structure fields')
        if not isinstance(entry['id'],str) or re.fullmatch('[a-z][a-z0-9_]{0,39}',entry['id']) is None or entry['id'] in seen or entry['id'] in previous_ids:raise ValueError('structure id')
        if any(not isinstance(entry[k],str) or not entry[k].strip() for k in ('rationale','expected_tradeoff')):raise ValueError('structure explanation')
        validate_structure(entry['structure']);h=digest(entry['structure'])
        if h in rules:raise ValueError('duplicate structure')
        seen.add(entry['id']);rules.add(h)
        for parent in parents:compile_skills(parent,entry['structure'],[],{'kind':'structure_submission_validation'})
    return value


def template_library(parents,structure):
    templates={};graphs=[]
    for index,parent in enumerate(parents):
        app=compile_skills(parent,structure,[],{'kind':'template_interface'})
        graphs.append({'program':index,'graph':app['graph']})
        for key,spec in app['graph']['templates'].items():
            if key in templates and templates[key]!=spec:raise ValueError('canonical template collision')
            templates[key]=spec
    return templates,graphs


def body_ast(body):
    return ast.dump(ast.parse(body),include_attributes=False)


def validate_versions(value,templates,parents,structure,retained=()):
    if type(value) is not dict or set(value)!={'versions'} or type(value['versions']) is not list or len(value['versions'])!=2:raise ValueError('two skill versions required')
    if len(retained)+2>8:raise ValueError('retained version capacity')
    known=[v['id'] for v in retained];seen=set(known);contents=set()
    for version in value['versions']:
        validate_skill_version(version,templates,known)
        if version['id'] in seen:raise ValueError('duplicate version id')
        seen.add(version['id']);changed=False;content=[]
        for patch in version['patches']:
            original=ast.parse(templates[patch['skill']]['function']).body[0]
            original_body=ast.Module(body=original.body,type_ignores=[])
            parsed=body_ast(patch['body'])
            changed|=parsed!=ast.dump(original_body,include_attributes=False)
            content.append((patch['skill'],parsed))
        key=digest(sorted(content))
        if not changed or key in contents:raise ValueError('unchanged or duplicate skill version')
        contents.add(key)
    versions=[*retained,*value['versions']]
    for parent in parents:
        # All versions are in the native validator's compilation scope; branch
        # selection in physical execution is still measured separately.
        compile_skills(parent,structure,versions,{'kind':'skill_body_submission_validation'},{'kind':'fixed','version':len(versions)})
    return value
