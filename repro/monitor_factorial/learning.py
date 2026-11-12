"""Paired intervention values, explicit inference costs, and empirical calibration."""
import math
import numpy as np

from repro.program_learning.artifacts import seal,digest

ACTIONS=('check','repair','refresh','model')
MARGINS=(.0,.2,.5,.0,.0,.1,.15,.0,.0)


def reward(row):
    r=row.get('result')
    if r is None or r.get('unknown_model_costs',0) or row.get('model_wall_s') is None:return None
    if any(r.get(k) is None for k in ('env_steps','public_state_queries','model_tokens','success')):return None
    return (float(bool(row['valid'] and r['success']))-.005*r['env_steps']-.01*r['public_state_queries']
            -.000005*r['model_tokens']-.0005*row['model_wall_s'])


def fitness(rows,reference):
    rewards=[reward(r) for r in rows.values()]
    if set(rows)!=set(reference):raise ValueError('fitness case sets differ')
    successes=sum(bool(r['valid'] and r.get('result') and r['result']['success']) for r in rows.values())
    regressions=sum(bool(reference[k]['valid'] and reference[k]['result']['success'] and not (r['valid'] and r.get('result') and r['result']['success'])) for k,r in rows.items())
    utility=sum(v if v is not None else -1. for v in rewards)
    return {'eligible':bool(rows) and all(r['valid'] for r in rows.values()) and all(v is not None for v in rewards),
        'episodes':len(rows),'successes':successes,'regressions':regressions,'utility':utility,
        'resource_cost':successes-utility,'unknown_cost_cases':sum(v is None for v in rewards)}


def choose(scores):
    eligible=[k for k,v in scores.items() if v['eligible']]
    if not eligible:return None
    return min(eligible,key=lambda k:(-scores[k]['successes'],scores[k]['regressions'],-scores[k]['utility'],k))


def archive(scores):
    eligible={k:v for k,v in scores.items() if v['eligible']}
    return sorted(k for k,v in eligible.items() if not any(
        other!=k and w['successes']>=v['successes'] and w['resource_cost']<=v['resource_cost']
        and (w['successes']>v['successes'] or w['resource_cost']<v['resource_cost']) for other,w in eligible.items()))


def fit_values(samples):
    if len({s['id'] for s in samples})!=len(samples):raise ValueError('duplicate physical intervention sample')
    coefficients={};support={};details={}
    for action in ACTIONS:
        data=[s for s in samples if s['action']==action]
        if not data:continue
        if any(len(s['features'])!=9 or not s.get('evidence_sha256') or not s.get('cluster') for s in data):raise ValueError('incomplete action sample')
        X=np.array([[1.,*s['features']] for s in data]);y=np.array([s['value'] for s in data])
        if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):raise ValueError('nonfinite action evidence')
        counts={c:sum(s['cluster']==c for s in data) for c in {s['cluster'] for s in data}}
        weights=np.array([1/counts[s['cluster']] for s in data]);penalty=np.eye(10);penalty[0,0]=1e-6
        beta=np.linalg.solve(X.T@(weights[:,None]*X)+penalty,X.T@(weights*y))
        coefficients[action]=beta.tolist()
        support[action]={'lower':X[:,1:].min(axis=0).tolist(),'upper':X[:,1:].max(axis=0).tolist(),'margins':list(MARGINS)}
        details[action]={'samples':len(data),'scene_clusters':len(counts),'positive_values':int(sum(y>0)),
            'weighted_training_mse':float(sum(weights*(X@beta-y)**2)/sum(weights))}
    return seal({'schema':'monitor-multiaction-values-v1','coefficients':coefficients,'support':support,'details':details,
        'samples_sha256':digest(samples),'utility':'valid_native_success - .005*steps - .01*queries - .000005*tokens - .0005*model_request_seconds',
        'scope':'single-intervention pathway effects; repeated interventions and extrapolation require independent validation'})


def learned_policy(model,threshold=0.):
    return {'kind':'learned','coefficients':model['coefficients'],'support':model['support'],
        'threshold':threshold,'max_model_calls':1,'unsupported_fallback':'check'}


def supported(bounds,features):
    if len(features)!=9 or any(not math.isfinite(x) for x in features):return False
    if any(len(bounds[k])!=9 for k in ('lower','upper','margins')):raise ValueError('incomplete support bounds')
    return all(a-margin<=x<=b+margin for x,a,b,margin in zip(features,bounds['lower'],bounds['upper'],bounds['margins']))


def calibrate(candidates,reference):
    scores={str(t):fitness(rows,reference) for t,rows in candidates.items()}
    reference_valid=bool(reference) and all(r['valid'] and reward(r) is not None for r in reference.values())
    eligible=[t for t,v in scores.items() if reference_valid and v['eligible'] and v['regressions']==0]
    selected=min(eligible,key=lambda t:(-scores[t]['successes'],-scores[t]['utility'],float(t))) if eligible else None
    return {'threshold':float(selected) if selected is not None else None,'fallback':'fixed_check' if selected is None else None,
        'reference_valid':reference_valid,'scores':scores,'scope':'empirical no-additional-failure condition on independent calibration scenes; no population safety guarantee'}
