"""Full native Python skill bodies with explicit input/output interfaces."""
import ast
import re

from repro.program_learning.analysis import SESSION_NAMES


def validate_skill_version(value,templates=None,known_parents=None):
    fields={'kind','id','parents','rationale','failure_boundary','patches'}
    if type(value) is not dict or set(value)!=fields or value['kind']!='skill_body':raise ValueError('skill version fields')
    if not isinstance(value['id'],str) or re.fullmatch('[a-z][a-z0-9_]{0,39}',value['id']) is None:raise ValueError('skill version id')
    if type(value['parents']) is not list or len(set(value['parents']))!=len(value['parents']):raise ValueError('version ancestry')
    if known_parents is not None and not set(value['parents'])<=set(known_parents):raise ValueError('unknown version parent')
    if any(not isinstance(value[k],str) or not value[k].strip() for k in ('rationale','failure_boundary')):raise ValueError('version rationale/boundary')
    if type(value['patches']) is not list or not 1<=len(value['patches'])<=4:raise ValueError('one to four skill bodies')
    if len({p['skill'] for p in value['patches']})!=len(value['patches']):raise ValueError('duplicate skill patch')
    for p in value['patches']:
        if set(p)!={'skill','arguments','output_count','body'}:raise ValueError('skill patch fields')
        if not isinstance(p['skill'],str) or re.fullmatch('[0-9a-f]{64}',p['skill']) is None:raise ValueError('canonical skill key')
        if type(p['arguments']) is not list or p['arguments']!=[f'arg{i}' for i in range(len(p['arguments']))]:raise ValueError('canonical skill arguments')
        if type(p['output_count']) is not int or not 0<=p['output_count']<=48:raise ValueError('output count')
        if not isinstance(p['body'],str) or not 0<len(p['body'])<=14000:raise ValueError('skill body size')
        if templates is not None:
            if p['skill'] not in templates:raise ValueError('unknown skill template')
            template=templates[p['skill']]
            if p['arguments']!=template['arguments'] or p['output_count']!=template['output_count']:raise ValueError('skill interface differs')
        tree=ast.parse(p['body'])
        if not tree.body or not isinstance(tree.body[-1],ast.Return):raise ValueError('skill body must finish with an explicit tuple return')
        forbidden=(ast.ClassDef,ast.AsyncFunctionDef,ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal,ast.Yield,ast.YieldFrom,ast.Await)
        if any(isinstance(n,forbidden) for n in ast.walk(tree)):raise ValueError('unsupported skill body construct')
        local=set(p['arguments'])
        for n in ast.walk(tree):
            if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store):local.add(n.id)
            elif isinstance(n,ast.FunctionDef):local.add(n.name)
            elif isinstance(n,ast.arg):local.add(n.arg)
        allowed=set(SESSION_NAMES)|{'str','sorted','all','any'}|local
        for n in ast.walk(tree):
            if isinstance(n,ast.Name) and (n.id.startswith('sl_') or isinstance(n.ctx,ast.Load) and n.id not in allowed):raise ValueError('unbound source or runtime name')
            if isinstance(n,ast.Attribute) and (n.attr=='task' or n.attr.startswith('_')):raise ValueError('private or identity access')
        class Returns(ast.NodeVisitor):
            def visit_FunctionDef(self,node):pass
            def visit_Return(self,node):
                if not isinstance(node.value,ast.Tuple) or len(node.value.elts)!=p['output_count']:raise ValueError('skill return interface differs')
        Returns().visit(tree)
    return value
