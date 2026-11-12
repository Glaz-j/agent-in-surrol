"""Counterexample exploration per measured step-equivalent resource cost."""
import math
import random
from repro.program_learning.artifacts import digest


def choose(candidates, history, *, mode, random_seed, horizon):
    if mode not in ('adaptive', 'random'): raise ValueError('unknown acquisition mode')
    ids = [c['id'] for c in candidates]
    seen = [h['candidate'] for h in history]
    if len(set(ids)) != len(ids) or len(set(seen)) != len(seen) or not set(seen) <= set(ids):
        raise ValueError('candidate/history identity mismatch')
    by_id = {c['id']: c for c in candidates}
    usable = [h for h in history if h['valid']]
    for h in usable:
        if not math.isfinite(h['score']) or not 0 <= h['score'] <= 4 or not math.isfinite(h['cost']) or h['cost'] < 1:
            raise ValueError('invalid measured acquisition evidence')
    rows = []
    prior_cost = 2*horizon + 40 + .001*8192 + .1*75
    for c in candidates:
        if c['id'] in seen: continue
        weights = [math.exp(-sum((x-y)**2 for x, y in zip(c['features'], by_id[h['candidate']]['features']))/.5) for h in usable]
        support = sum(weights)
        mean = sum(w*h['score'] for w, h in zip(weights, usable))/(1+support)
        cost = (prior_cost + sum(w*h['cost'] for w, h in zip(weights, usable)))/(1+support)
        exploration = math.sqrt(2*math.log(2+len(history))/(1+support))
        rows.append({'candidate': c['id'], 'mean': mean, 'support': support,
                     'estimated_resource_units': cost, 'exploration': exploration, 'acquisition': (mean+exploration)/cost})
    rows.sort(key=lambda r: r['candidate'])
    selected = (random.Random(random_seed).choice(rows)['candidate'] if mode == 'random'
                else min(rows, key=lambda r: (-r['acquisition'], r['candidate']))['candidate']) if rows else None
    return {'mode': mode, 'selected': selected, 'history_sha256': digest(history), 'random_seed': random_seed,
            'ranking': rows, 'prior_cost': prior_cost,
            'resource_units': 'steps + 2*state_queries + .001*tokens + .1*model_request_seconds',
            'interpretation': 'cost-aware kernel exploration heuristic; no calibrated posterior claim'}
