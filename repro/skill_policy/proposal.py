"""Full-body proposals over role interfaces with native return preservation.

An interface can match many incompatible contexts. The model receives explicit
argument roles and must express applicability in its code; matching alone does
not establish positive transfer. Real interventions still determine competence.
"""
import ast

from repro.program_learning.artifacts import digest
from repro.skill_roles.compiler import compile_roles
from repro.skill_learning.proposal import VERSION_SYSTEM,VERSION_TOOL,body_ast
from repro.skill_learning.versions import validate_skill_version

SYSTEM=VERSION_SYSTEM+'''
These templates use PUBLIC API ARGUMENT ROLES, not exact source-expression shapes.
argument_roles[i] states what arg{i} means. The template includes every optional
argument's native default, and all calls to this API method share that interface.
The same method may approach, acquire, transport or release objects; applicability
must depend on the actual parameters and public observations, not on the template
key alone. Preserve the original behavior when the evidence does not support a
change in that context. Do not assume every matched call is the failed phase.
Every atomic template returns a ONE-ELEMENT TUPLE containing the native API result.
Downstream source code may inspect that result's attributes even if a training
example discards it. Preserve its type and meaning, including the final reported
physical outcome. New observations/actions are charged and can introduce regressions.
Develop alternatives from the supplied paired evidence. Source-shape coverage is
an interface property, never evidence that an alternative works on a new task.
'''


def template_library(parents):
    templates={};graphs=[]
    for i,parent in enumerate(parents):
        app=compile_roles(parent,[],{'kind':'role_body_interface'})
        graphs.append({'program':i,'graph':app['graph']})
        for key,spec in app['graph']['templates'].items():
            if key in templates and templates[key]!=spec:raise ValueError('role interface collision')
            templates[key]=spec
    return templates,graphs


def validate_versions(value,templates,parents,retained=()):
    if type(value) is not dict or set(value)!={'versions'} or type(value['versions']) is not list or len(value['versions'])!=2:raise ValueError('exactly two role skill alternatives')
    if len(retained)+2>8:raise ValueError('version capacity')
    known=[v['id'] for v in retained];seen=set(known);contents=set()
    for version in value['versions']:
        validate_skill_version(version,templates,known)
        if version['id'] in seen:raise ValueError('duplicate version id')
        seen.add(version['id']);changed=False;content=[]
        for patch in version['patches']:
            fn=ast.parse(templates[patch['skill']]['function']).body[0]
            parsed=body_ast(patch['body']);changed|=parsed!=ast.dump(ast.Module(body=fn.body,type_ignores=[]),include_attributes=False)
            content.append((patch['skill'],parsed))
        key=digest(sorted(content))
        if not changed or key in contents:raise ValueError('identity or duplicate alternative')
        contents.add(key)
    versions=[*retained,*value['versions']]
    for parent in parents:compile_roles(parent,versions,{'kind':'role_body_validation'},{'kind':'fixed','version':len(versions)})
    return value
