"""Construct a common program/condition bank without consulting outcomes.

Acquisition replays on this bank isolate experiment selection. They are not
independent LLM searches and do not establish a new program's held-out success.
"""
import copy

from repro.program_learning.artifacts import read, sha, digest
from repro.adaptive_monitor.acquisition import choose

WARM_PARAMETERS = (
    {'dx': 0., 'dy': 0., 'start': 6, 'duration': 6, 'gain': 1.},
    {'dx': 0., 'dy': 0., 'start': 6, 'duration': 6, 'gain': .25},
    {'dx': .006, 'dy': .003, 'start': 6, 'duration': 12, 'gain': .25},
)
REPLAY_SEEDS = (27101, 27102, 27103)


def program_pool(prior, root):
    """All original seed + A/random proposals, with no winner-based filtering."""
    values = []
    paths = [(prior/'seed-candidate.json', 'seed', None)]
    paths += [(prior/'search'/branch/f'round{rnd}/proposal/submission.json', branch, rnd)
              for branch in ('A', 'random_search') for rnd in (0, 1)]
    for path, branch, rnd in paths:
        value = read(path)
        candidates = [value] if branch == 'seed' else value['candidates']
        for candidate in candidates:
            executable = {k: candidate['pair'][k]
                          for k in ('policy_rules', 'monitor_expression', 'repair_body')}
            values.append({'id': candidate['pair']['id'], 'candidate': candidate,
                'origin': {'branch': branch, 'round': rnd},
                'ref': {'path': path.relative_to(root).as_posix(), 'sha256': sha(path)},
                'executable_sha256': digest({'pair': executable, 'layout': candidate['layout']})})
    if len(values) != 9 or len({v['id'] for v in values}) != 9:
        raise ValueError('historical candidate inventory differs')
    return values


def condition_pool(pool, size=12):
    """Warm cases plus farthest-point coverage in the existing public design.

    Only scenario design features enter selection; no rollout label is accepted.
    Ties are resolved by immutable condition identifiers.
    """
    by_id = {c['id']: c for c in pool}
    if len(by_id) != len(pool) or not 3 <= size <= len(pool):
        raise ValueError('condition coverage or requested size differs')
    dimensions = {len(c['features']) for c in pool}
    if len(dimensions) != 1 or not all(dimensions):
        raise ValueError('incompatible condition features')
    selected = []
    for parameters in WARM_PARAMETERS:
        matches = [c for c in pool if c['parameters'] == parameters]
        if len(matches) != 1:
            raise ValueError('missing or duplicate warm condition')
        selected.append(matches[0]['id'])
    while len(selected) < size:
        def distance(candidate):
            return min(sum((x-y)**2 for x, y in zip(candidate['features'], by_id[s]['features']))
                       for s in selected)
        pick = min((c for c in pool if c['id'] not in selected),
                   key=lambda c: (-distance(c), c['id']))
        selected.append(pick['id'])
    return {'warm_ids': selected[:3], 'conditions': [copy.deepcopy(by_id[s]) for s in selected],
            'selection': 'fixed warm cases, then farthest-point design coverage; no execution outcomes'}


def replay(design, observations, *, mode, random_seed, horizon, rounds=3):
    """Reveal only selected labels to the unchanged historical acquisition rule.

    The caller pays for and audits the complete shared bank separately. Cost
    below is the known paired resource score exposed by a simulated query policy,
    not a claim that the full bank was free or that a new search was executed.
    """
    pool = design['conditions']
    ids = {c['id'] for c in pool}
    warm = design['warm_ids']
    if set(observations) != ids or len(ids) != len(pool) or len(set(warm)) != len(warm) or not set(warm) <= ids:
        raise ValueError('replay bank coverage differs')
    if type(rounds) is not int or not 0 <= rounds <= len(ids)-len(warm):
        raise ValueError('replay query ceiling differs')
    history = []
    decisions = []
    def reveal(cid):
        row = copy.deepcopy(observations[cid])
        if row['candidate'] != cid:
            raise ValueError('counterexample label identity differs')
        history.append(row)
    for cid in warm:
        reveal(cid)
    warm_history = copy.deepcopy(history)
    for step in range(rounds):
        decision = choose(pool, history, mode=mode, random_seed=random_seed+step, horizon=horizon)
        if decision['selected'] is None or decision['selected'] in {h['candidate'] for h in history}:
            raise ValueError('acquisition did not select an unobserved condition')
        decisions.append(decision)
        reveal(decision['selected'])
    new = history[len(warm):]
    return {'mode': mode, 'random_seed': random_seed, 'rounds': rounds,
            'warm_history': warm_history, 'decisions': decisions, 'revealed_history': history,
            'new_known_score': sum(h['score'] for h in new if h['valid']),
            'new_invalid_labels': sum(not h['valid'] for h in new),
            'revealed_known_resource_score': sum(h['cost'] for h in history if h.get('cost') is not None),
            'revealed_unknown_cost_pairs': sum(h.get('cost') is None for h in history),
            'revealed_pairs': len(history),
            'scope': 'offline acquisition diagnostic on a separately charged common bank; not an independent generation-search repeat'}
