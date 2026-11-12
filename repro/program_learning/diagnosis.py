"""Executable competing hypotheses; proposals remain empirically unvalidated."""
from __future__ import annotations

import ast
import copy
import math

import repro.code_as_action
from repro.repair.candidate import (SCHEMA, validate_candidate, candidate_responses,
    verify_source_parent)
from repro.repair.generation import SUBMIT_CANDIDATE_TOOL
from .active import ActiveDiagnosis, distribution
from .artifacts import seal, validate_program, digest


def obj(properties):
    return {'type':'object','additionalProperties':False,'properties':properties,'required':list(properties)}


TEXT={'type':'string','minLength':1}
PROBS=obj({outcome:{'type':'number','minimum':0,'maximum':1} for outcome in ('00','01','10','11')})
CELL_SCHEMA=SUBMIT_CANDIDATE_TOOL['function']['parameters']['properties']['cells']
FINISH_SCHEMA=SUBMIT_CANDIDATE_TOOL['function']['parameters']['properties']['finish']
INTERVENTION=obj({'mechanism':TEXT,'changed_dependency':TEXT,'expected_cost':{'type':'number','exclusiveMinimum':0},
    'likelihoods':obj({h:PROBS for h in ('h0','h1','other')}),'cells':CELL_SCHEMA,'finish':FINISH_SCHEMA})
DIAGNOSIS_TOOL={'type':'function','function':{'name':'submit_experiments',
    'description':'Submit competing causal hypotheses, pre-outcome probabilistic predictions and two executable interventions.',
    'parameters':obj({'hypotheses':obj({h:TEXT for h in ('h0','h1','other')}),
        'prior':obj({h:{'type':'number','exclusiveMinimum':0,'maximum':1} for h in ('h0','h1','other')}),
        'experiments':obj({e:INTERVENTION for e in ('e0','e1')})})}}


def validate_submission(value,parent):
    if set(value)!={'hypotheses','prior','experiments'}:raise ValueError('submission fields differ')
    hs={'h0','h1','other'}
    if set(value['hypotheses'])!=hs or set(value['prior'])!=hs or set(value['experiments'])!={'e0','e1'}:
        raise ValueError('hypothesis/experiment coverage differs')
    if any(type(t) is not str or not t.strip() for t in value['hypotheses'].values()):
        raise ValueError('empty hypothesis')
    distribution(value['prior'])
    if any(p<=0 for p in value['prior'].values()):raise ValueError('no prior support')
    bundle,_=validate_program(parent)
    if parent['kind']!='original':raise ValueError('pilot requires direct original ancestry')
    experiments={};candidates={}
    for name,e in value['experiments'].items():
        if set(e)!={'mechanism','changed_dependency','expected_cost','likelihoods','cells','finish'}:
            raise ValueError('intervention fields differ')
        if any(type(e[k]) is not str or not e[k].strip() for k in ('mechanism','changed_dependency')):
            raise ValueError('missing executable intervention explanation')
        if (type(e['expected_cost']) not in (int,float) or not math.isfinite(e['expected_cost'])
                or not 0<e['expected_cost']<=2*parent['max_episode_steps']):
            raise ValueError('expected paired simulation cost outside native horizons')
        if set(e['likelihoods'])!=hs:raise ValueError('hypothesis coverage')
        for p in e['likelihoods'].values():
            distribution(p)
            if set(p)!={'00','01','10','11'} or any(x<.01 for x in p.values()):
                raise ValueError('full outcome support >= .01 required in uncalibrated pilot')
        candidate=validate_candidate({'schema':SCHEMA,'task':parent['task'],
            'source_bundle_sha256':bundle['bundle_sha256'],
            'parent_policy_sha256':parent['source_policy_sha256'],'cells':e['cells'],'finish':e['finish']})
        verify_source_parent(candidate,bundle)
        for cell in candidate['cells']:
            if any(isinstance(n,ast.Attribute) and n.attr=='task' for n in ast.walk(ast.parse(cell['code']))):
                raise ValueError('task identity is not an admissible policy feature')
        candidates[name]=candidate
        experiments[name]={k:copy.deepcopy(e[k]) for k in ('expected_cost','likelihoods')}
    model={'schema':'intervention-hypotheses-v1','prediction_provenance':{
        'kind':'Astra_subjective_predictions_uncalibrated','submission_content_sha256':digest(value)},
        'prior':value['prior'],'experiments':experiments}
    ActiveDiagnosis(model)
    if candidates['e0']['cells']==candidates['e1']['cells']:raise ValueError('identical interventions')
    return {'raw_submission':value,'prediction_model':model,'candidates':candidates}


def candidate_program(parent,candidate,proposal_ref):
    bundle,_=validate_program(parent)
    verify_source_parent(candidate,bundle)
    p={k:copy.deepcopy(v) for k,v in parent.items() if k!='sha256'}
    p.update(kind='candidate',candidate=candidate,responses=candidate_responses(candidate),
        parent_program_sha256=parent['sha256'],proposal_refs=[proposal_ref])
    result=seal(p);validate_program(result)
    return result
