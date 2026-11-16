"""Check actual context delivery and rank two candidates on paired successes."""


def monitor_evidence(events, sites, masked):
    if [e['index'] for e in events] != list(range(len(events))) or len(events) > len(sites):
        raise ValueError('source monitor order/coverage differs')
    repairs = []
    last_step = -1
    for event in events:
        expected = [False, []] if masked else sites[event['index']]['descriptor']
        if event.get('continuation') != expected:
            raise ValueError('runtime continuation differs from declared source/mask')
        if (type(event['step']) is not int or not last_step <= event['step'] <= 50
                or type(event['repair_steps']) is not int or not 0 <= event['repair_steps'] <= 14):
            raise ValueError('recovery clock/cap differs')
        last_step = event['step']
        if any(type(event[key]) is not bool for key in ('check', 'allowed', 'fired', 'repaired')):
            raise ValueError('explicit monitor decision booleans required')
        if event['check'] and not event['allowed']:
            raise ValueError('monitor runs at a disallowed boundary')
        if event['fired'] and not event['check']:
            raise ValueError('unchecked monitor fired')
        if event['repaired']:
            if not event['check'] or not event['fired']:
                raise ValueError('repair executed without its applicability decision')
            repairs.append(event)
        elif event['repair_steps']:
            raise ValueError('unmarked physical recovery')
    if len(repairs) > 2:
        raise ValueError('native recovery invocation cap exceeded')
    return repairs


def rank_pair(names, tables):
    """Two candidates only; never reward shorter failed episodes as efficiency."""
    if len(names) != 2 or set(tables[names[0]]) != set(tables[names[1]]):
        raise ValueError('two complete matched candidate tables required')
    left, right = names
    successes = {n: sum(r['valid'] and r['success'] for r in tables[n].values()) for n in names}
    common = [cid for cid in tables[left] if all(tables[n][cid]['valid'] and tables[n][cid]['success'] for n in names)]
    costs = {n: {k: sum(tables[n][cid][k] for cid in common) for k in ('steps', 'queries')} for n in names}
    # The input order is the frozen candidate-index tie breaker.
    ordered = sorted(names, key=lambda n: (-successes[n], costs[n]['steps'], costs[n]['queries'], names.index(n)))
    return {'ranked': ordered, 'successes': successes, 'joint_success_cases': common,
        'joint_success_costs': costs, 'scope': 'Within one branch and one exposed cohort; no independent search or transfer claim.'}


def qualify_clean_pairs(cases, table, records):
    """Retain all measured costs/outcomes when a paired control is invalid."""
    by_case = {r['case']: r for r in records}
    if set(by_case) != set(table) or {c['id'] for c in cases} != set(table):
        raise ValueError('complete pairing tables required')
    for case in cases:
        cid = case['id']
        if not table[cid]['supported']: continue
        valid_clean = table[case['reference_case']]['valid']
        by_case[cid]['checks']['paired_clean_semantic_valid'] = valid_clean
        if not valid_clean:
            table[cid].update(valid=False, success=False)
            by_case[cid].update(valid=False, success=False)
