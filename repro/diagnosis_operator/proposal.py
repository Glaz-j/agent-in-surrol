"""Predict executable interventions before observing their paired outcomes."""
import math

from repro.program_learning.active import ActiveDiagnosis,distribution
from repro.program_learning.diagnosis import obj,TEXT,PROBS
from repro.program_learning.artifacts import digest
from repro.operator_learning.proposal import SYSTEM as OPERATOR_SYSTEM

EVOLVE_SYSTEM=OPERATOR_SYSTEM.split('At round 0')[0]+'''
This study always starts with an existing operator library. Submit two mutations (one parent each)
and one merge (at least two parents), using supplied parent IDs. IDs must match [a-z][a-z0-9_]{0,39}
and must not repeat a previous ID. The seed examples are shared historical inputs. Prospective paired
evidence, including failures and regressions, is supplied separately. Learn from both successes and
negative evidence; do not claim that a plausible explanation proves a causal effect. Produce local
executable operators usable on other programs; do not encode program indexes, task or scene identities.
'''

PREDICT_SYSTEM='''Construct competing, falsifiable failure explanations and predict outcomes of the supplied
executable repair operators. You are not allowed to rewrite their code in this response. Each program
has hypotheses h0, h1 and an explicit other hypothesis, with positive priors summing to one. For every
operator and hypothesis, predict paired native-success outcomes 00,01,10,11. The first digit refers to
the original program and the second to its operator-transformed program, from the same fresh scene.
Every outcome must have probability at least .01; each distribution sums to one. expected_cost is
TOTAL steps of both complete executions, positive and <=100. These are subjective, uncalibrated
predictions, not proven causes. Use public execution feedback and code dependencies. Structural
applicability/no-match information is supplied; unchanged programs cannot be causally repaired by an
operator that does not match. Do not use task/seed/scenario IDs as policy features. Public feedback
is chronological and explicitly truncated. Past evidence is from this branch only. No evaluation
outcomes are available. Return exactly one entry for each of p0,p1,p2 and each supplied operator.
'''


def prediction_tool(ids):
    experiment=obj({'expected_cost':{'type':'number','exclusiveMinimum':0,'maximum':100},
        'likelihoods':obj({h:PROBS for h in ('h0','h1','other')})})
    program=obj({'hypotheses':obj({h:TEXT for h in ('h0','h1','other')}),
        'prior':obj({h:{'type':'number','exclusiveMinimum':0,'maximum':1} for h in ('h0','h1','other')}),
        'experiments':obj({oid:experiment for oid in ids})})
    return {'type':'function','function':{'name':'predict_interventions','description':'Pre-outcome paired predictions for three programs.',
        'parameters':obj({'programs':obj({f'p{i}':program for i in range(3)})})}}


def validate_predictions(value,ids):
    if type(value) is not dict or set(value)!={'programs'} or set(value['programs'])!={'p0','p1','p2'}:raise ValueError('program coverage')
    models={};hs={'h0','h1','other'}
    for key,p in value['programs'].items():
        if set(p)!={'hypotheses','prior','experiments'} or set(p['hypotheses'])!=hs:raise ValueError('prediction fields')
        if any(not isinstance(s,str) or not s.strip() for s in p['hypotheses'].values()):raise ValueError('empty explanation')
        distribution(p['prior'])
        if set(p['prior'])!=hs or any(v<=0 for v in p['prior'].values()):raise ValueError('prior support')
        if set(p['experiments'])!=set(ids):raise ValueError('operator coverage')
        for e in p['experiments'].values():
            if set(e)!={'expected_cost','likelihoods'} or set(e['likelihoods'])!=hs:raise ValueError('experiment fields')
            cost=e['expected_cost']
            if type(cost) not in (float,int) or not math.isfinite(cost) or not 0<cost<=100:raise ValueError('paired cost outside horizon')
            for likelihood in e['likelihoods'].values():
                distribution(likelihood)
                if set(likelihood)!={'00','01','10','11'} or min(likelihood.values())<.01:raise ValueError('likelihood support')
        model={'schema':'intervention-hypotheses-v1','prediction_provenance':{
            'kind':'Astra_subjective_uncalibrated','submission_content_sha256':digest(value),'program':key},
            'prior':p['prior'],'experiments':p['experiments']}
        ActiveDiagnosis(model);models[key]=model
    return {'raw_submission':value,'models':models}
