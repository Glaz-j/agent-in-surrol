"""Cost-aware kernel exploration; scores are heuristics, not calibrated risks."""
import math
import random

from repro.program_learning.artifacts import digest


def choose(candidates, history, *, mode, random_seed, horizon):
    if mode not in ('adaptive', 'random'):
        raise ValueError('unknown acquisition mode')
    ids = [c['id'] for c in candidates]
    seen = [h['candidate'] for h in history]
    if len(set(ids)) != len(ids) or len(set(seen)) != len(seen) or not set(seen) <= set(ids):
        raise ValueError('candidate or history identity mismatch')
    by_id = {c['id']: c for c in candidates}
    usable = [h for h in history if h['valid']]
    for h in usable:
        if (not math.isfinite(h['score']) or not 0 <= h['score'] <= 4
                or not math.isfinite(h['cost']) or not 1 <= h['cost'] <= 2 * horizon):
            raise ValueError('invalid physical evidence')
    rows = []
    for c in candidates:
        if c['id'] in seen:
            continue
        weights = [math.exp(-sum((x-y)**2 for x, y in zip(c['features'], by_id[h['candidate']]['features'])) / .5)
                   for h in usable]
        support = sum(weights)
        # One conservative pseudo-observation prevents unvisited regions from
        # becoming arbitrarily cheap. Separate task searches prevent task-ID fitting.
        mean = sum(w*h['score'] for w, h in zip(weights, usable)) / (1 + support)
        cost = (2*horizon + sum(w*h['cost'] for w, h in zip(weights, usable))) / (1 + support)
        exploration = math.sqrt(2 * math.log(2 + len(history)) / (1 + support))
        rows.append({'candidate': c['id'], 'mean': mean, 'support': support,
                     'estimated_steps': cost, 'exploration': exploration,
                     'acquisition': (mean + exploration) / cost})
    rows.sort(key=lambda r: r['candidate'])
    if not rows:
        selected = None
    elif mode == 'random':
        selected = random.Random(random_seed).choice(rows)['candidate']
    else:
        selected = min(rows, key=lambda r: (-r['acquisition'], r['candidate']))['candidate']
    return {'mode': mode, 'selected': selected, 'history_sha256': digest(history),
            'random_seed': random_seed, 'ranking': rows,
            'interpretation': 'kernel exploration index per predicted simulation step; not a posterior probability'}


def select_confirmation(history, count=2):
    """Freeze a shortlist using development outcomes only; invalid trials stay paid."""
    return [r['candidate'] for r in sorted((h for h in history if h['valid']),
            key=lambda h: (-h['score'], h['cost'], h['candidate']))[:count]]
