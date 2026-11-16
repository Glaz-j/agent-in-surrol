"""Retain the native compiler while admitting exact audited source descendants.

The frozen compiler deliberately accepts only original programs. This adapter
has the same function body except for that source-kind predicate. Candidate
parents are admitted only by equality with the four immutable, parity-audited
inline programs. No source is relabeled as original and no native check is
removed. All output programs bind the actual candidate parent hash.
"""
import ast
import copy
import json
import textwrap

from repro.monitor_learning.compiler import FEATURES, RUNTIME, need, validate_pair
from repro.program_learning.artifacts import ROOT, read, sha, verify_seal, validate_program
from repro.program_learning.analysis import python_cells
from repro.program_learning.diagnosis import candidate_program
from repro.repair.candidate import SCHEMA, validate_candidate
from repro.operator_learning.edits import rewrite_cells

PAIR_ROOT = ROOT/'runs/recovery-suffix-pair-parity-v1-20261116'
PAIR_PROOF = ROOT/'results/recovery-suffix-pair-parity-v1-20261116/final-audit.json'


def source_allowed(parent):
    if parent['kind'] == 'original':
        return True
    if parent['kind'] != 'candidate':
        return False
    manifest = verify_seal(read(PAIR_ROOT/'manifest.json'))
    proof = verify_seal(read(PAIR_PROOF))
    if not (proof['complete_accounting'] and proof['all_native_parity']
            and proof['manifest_sha256'] == manifest['sha256']
            and proof['terminal_sha256'] == sha(PAIR_ROOT/'results.json')
            and proof['auditor_sha256'] == sha(ROOT/'scripts/run_recovery_suffix_pair_parity.py')):
        raise ValueError('verified source-pair qualification required')
    for case in manifest['cases']:
        path = 'prepared/inline/'+case['id']+'.json'
        if sha(PAIR_ROOT/path) != manifest['inputs'][path] or sha(PAIR_ROOT/path) != proof['raw_inputs'][path]:
            raise ValueError('source-pair parent drift')
        approved = read(PAIR_ROOT/path)['program']
        if parent == approved:
            original = read(PAIR_ROOT/'prepared/snapshot'/(case['id']+'.json'))['program']
            return parent['parent_program_sha256'] == original['sha256']
    return False


def compile_pair(parent,pair,mode,proposal_ref,*,probe=-1,coefficients=None,threshold=0.0):
    validate_pair(pair);bundle,_=validate_program(parent)
    need(source_allowed(parent) and parent['task'] not in ('ECMReach','MisOrient','StaticTrack','ActiveTrack'),'this compiler requires original PSM code')
    need(mode in ('never','probe','always','threshold','periodic','learned'),'unknown allocation mode')
    coefficients=coefficients if coefficients is not None else [0.0]*(len(FEATURES)+1)
    import math
    need(len(coefficients)==len(FEATURES)+1 and all(type(x) in (int,float) and math.isfinite(x) for x in coefficients),'finite allocator coefficients required')
    need(type(probe) is int and type(threshold) in (int,float) and math.isfinite(threshold),'invalid probe/threshold')
    cells=[{'title':f'cell-{i}','code':c['code']} for i,c in enumerate(python_cells(parent['responses']))]
    if pair['policy_rules']:cells,policy_edits=rewrite_cells(cells,{'rules':pair['policy_rules']})
    else:policy_edits=[]
    instrumented=[]
    class Instrument(ast.NodeTransformer):
        def visit_Attribute(self,node):
            if isinstance(node.value,ast.Name) and node.value.id=='robo':
                names={'state':'pl_observe','move_to':'pl_move','set_gripper':'pl_grip','move_to_both':'pl_both'}
                if node.attr in names:return ast.copy_location(ast.Name(id=names[node.attr],ctx=node.ctx),node)
                need(node.attr not in ('home',),'untracked physical API in monitored policy')
            return self.generic_visit(node)
    for cell in cells:
        tree=ast.parse(cell['code'])
        need(not any(isinstance(n,ast.Name) and n.id.startswith('pl_') for n in ast.walk(tree)),'compiler name collision')
        tree=ast.fix_missing_locations(Instrument().visit(tree))
        instrumented.append({'title':cell['title'],'code':ast.unparse(tree)})
    code=RUNTIME.replace('MODE_LITERAL',repr(mode)).replace('PROBE_LITERAL',str(probe)).replace('COEFFICIENTS_LITERAL',repr(coefficients)).replace('THRESHOLD_LITERAL',repr(float(threshold)))
    code=code.replace('MONITOR_EXPRESSION',pair['monitor_expression']).replace('REPAIR_BODY',textwrap.indent(pair['repair_body'],'    '))
    finish=None
    for response in parent['responses']:
        for call in response.get('tool_calls',[]):
            if call['function']['name']=='finish':finish=json.loads(call['function']['arguments'])
    candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],'source_bundle_sha256':bundle['bundle_sha256'],
        'parent_policy_sha256':parent['source_policy_sha256'],'cells':[{'title':'monitor-runtime','code':code},*instrumented],'finish':finish})
    return {'program':candidate_program(parent,candidate,proposal_ref),'policy_edits':policy_edits,
            'mode':mode,'probe':probe,'coefficients':coefficients,'threshold':threshold,'features':list(FEATURES)}
