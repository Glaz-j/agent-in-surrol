"""Fit paid-check pathway value from single-checkpoint physical interventions."""
import json
import math
from pathlib import Path

import numpy as np

from repro.program_learning.artifacts import read,digest,seal
from .compiler import FEATURES


def runtime_valid(directory,result,process):
    """A completed conversation is insufficient when a Python cell failed."""
    if not (not process['exit_code'] and not process['timed_out'] and result
            and result['status']=='completed' and result['error'] is None):return False
    turns=read(Path(directory)/'tool_turns.json')
    return bool(turns and all(t.get('ok') is True and not t.get('sandbox_flags') for t in turns)
                and result['responses_consumed']==result['responses_available'])


def events(directory):
    messages=read(Path(directory)/'native_runtime/messages.json');rows=[]
    for m in messages:
        if m.get('role')!='tool':continue
        try:payload=json.loads(m['content'])
        except (ValueError,TypeError):continue
        for line in payload.get('stdout','').splitlines():
            if line.startswith('MONITOR_EVENT '):
                value=json.loads(line[len('MONITOR_EVENT '):])
                if len(value['features'])!=len(FEATURES) or not all(math.isfinite(x) for x in value['features']):
                    raise ValueError('invalid runtime feature vector')
                rows.append(value)
    if [x['index'] for x in rows]!=list(range(len(rows))):
        raise ValueError('monitor trace missing, duplicated or out of order')
    return rows


def utility(result):
    return float(result['success'])-.005*result['env_steps']-.01*result['public_state_queries']


def fit_value(samples,*,ridge=1.0):
    """Samples are paired rollouts; same-scene probes share total cluster weight.

    The learned effect is for observing + running the generated monitor and
    conditional repair, not a claim about pure information alone. Repeated
    rollout branches do not become independent statistical observations.
    """
    if not samples:raise ValueError('no valid reached probe evidence')
    ids=[s['pair_id'] for s in samples]
    if len(set(ids))!=len(ids):raise ValueError('duplicate intervention pair')
    for s in samples:
        if len(s['features'])!=len(FEATURES) or not s.get('evidence_sha256') or not s.get('cluster'):
            raise ValueError('missing feature or evidence provenance')
        if not all(math.isfinite(float(x)) for x in [*s['features'],s['value']]):raise ValueError('non-finite sample')
    counts={c:sum(x['cluster']==c for x in samples) for c in {s['cluster'] for s in samples}}
    X=np.asarray([[1.,*s['features']] for s in samples]);y=np.asarray([s['value'] for s in samples])
    w=np.asarray([1/counts[s['cluster']] for s in samples]);penalty=np.eye(X.shape[1])*ridge
    penalty[0,0]=1e-6
    beta=np.linalg.solve(X.T@(w[:,None]*X)+penalty,X.T@(w*y))
    prediction=X@beta
    return seal({'schema':'monitor-check-value-v1','features':list(FEATURES),'coefficients':beta.tolist(),
        'ridge':ridge,'sample_count':len(samples),'cluster_count':len(counts),'samples_sha256':digest(samples),
        'weighted_training_mse':float(np.sum(w*(prediction-y)**2)/w.sum()),
        'utility':'native_success - .005 * simulation_steps - .01 * state_queries',
        'scope':'single-checkpoint intervention effect; deployment with multiple checks requires separate validation'})


def calibration(candidates,reference):
    """Select threshold on independent calibration outcomes, never fit outcomes.

    Empirical no-additional-failure constraint; uncertainty remains explicit.
    With this pilot's small support this is not a formal safety certificate.
    """
    rows=[]
    for threshold,outcomes in candidates.items():
        if set(outcomes)!=set(reference):raise ValueError('calibration coverage differs')
        regressions=sum(reference[k]['success'] and not v['success'] for k,v in outcomes.items())
        successes=sum(v['success'] for v in outcomes.values())
        costs=sum(v['public_state_queries']+.5*v['env_steps'] for v in outcomes.values())
        rows.append({'threshold':float(threshold),'regressions':regressions,'successes':successes,'cost':costs})
    eligible=[r for r in rows if r['regressions']==0]
    selected=min(eligible,key=lambda r:(-r['successes'],r['cost'],r['threshold'])) if eligible else None
    return {'selected_threshold':selected['threshold'] if selected else None,'fallback':'always' if selected is None else None,
        'rows':rows,'episodes':len(reference),'scope':'empirical relative-failure constraint on calibration episodes; no population risk guarantee'}
