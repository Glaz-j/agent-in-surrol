"""Prespecified exploratory gate for expanding from two to ten training seeds.

The caller must first audit native executions, paired initial conditions and
selector/body attribution. This pure decision rule is not that execution audit
and is not a statistical test of generalization or policy improvement.
"""
import math


def _metrics(rows, case_ids):
    if set(rows) != set(case_ids):
        raise ValueError('gate requires complete common-case coverage')
    successes, steps, queries = {}, 0, 0
    for cid in case_ids:
        row = rows[cid]
        if not row.get('valid') or not isinstance(row.get('result'), dict):
            return None
        result = row['result']
        if (type(result.get('success')) is not bool
                or any(type(result.get(k)) is not int or result[k] < 0
                       for k in ('env_steps', 'public_state_queries'))):
            raise ValueError('native success and finite integer costs required')
        successes[cid] = result['success']
        steps += result['env_steps']
        queries += result['public_state_queries']
    return {'success': successes, 'steps': steps, 'queries': queries}


def decide(candidate, references, events, new_body_ids, *, training_valid,
           minimum_step_reduction=.10):
    """A local repair must contribute to a complete task or meaningful cost gain.

    references must include both the simple guard and the fixed learned library.
    The union of their successful cases is a deliberately strong gate, not a
    deployable oracle baseline. All observed failures remain in the result.
    """
    if (set(references) != {'simple', 'fixed_library'} or type(training_valid) is not bool
            or type(minimum_step_reduction) not in (float, int)
            or not math.isfinite(minimum_step_reduction) or not 0 < minimum_step_reduction < 1):
        raise ValueError('invalid prespecified expansion gate')
    case_ids = sorted(candidate)
    if not case_ids or not isinstance(new_body_ids, (list, tuple, set)) or len(set(new_body_ids)) != len(new_body_ids):
        raise ValueError('nonempty cases and unique new-body identities required')
    new_body_ids = set(new_body_ids)
    observed = set()
    for event in events:
        if (event['case'] not in candidate or type(event['matches']) is not bool
                or type(event['steps']) is not int or event['steps'] < 0):
            raise ValueError('invalid audited body event')
        if event['chosen'] in new_body_ids and event['steps'] > 0 and event['matches']:
            observed.add(event['case'])
    values = {'candidate': _metrics(candidate, case_ids)}
    values.update({name: _metrics(rows, case_ids) for name, rows in references.items()})
    valid = training_valid and all(v is not None for v in values.values()) and all(e['matches'] for e in events)
    result = {'eligible': False, 'training_and_validation_valid': valid,
              'case_ids': case_ids, 'new_body_positive_step_cases': sorted(observed),
              'minimum_step_reduction': minimum_step_reduction,
              'unique_complete_task_gains': [], 'regressions_against_reference_union': [],
              'gain_with_new_body_execution': [], 'cost_gate': False,
              'scope': 'Exploratory development gate only. A reference-success union is used to avoid '
                       'expanding on gains over a weak selector. It is not an executable baseline '
                       'or independent evidence of generalization.'}
    if not valid:
        result['reason'] = 'incomplete_or_invalid_training_validation_or_attribution'
        return result
    proposed = values['candidate']
    reference_union = {cid: any(values[name]['success'][cid] for name in references) for cid in case_ids}
    gains = [cid for cid in case_ids if proposed['success'][cid] and not reference_union[cid]]
    regressions = [cid for cid in case_ids if reference_union[cid] and not proposed['success'][cid]]
    gain_execution = sorted(set(gains) & observed)
    # Cost comparison requires the exact same success pattern for all three
    # methods, so cheap failures or differing case subsets cannot create savings.
    same_outcomes = all(proposed['success'] == values[name]['success'] for name in references)
    reference_steps = min(values[name]['steps'] for name in references)
    reference_queries = min(values[name]['queries'] for name in references)
    reduction = 1-proposed['steps']/reference_steps if reference_steps else None
    cost_gate = bool(same_outcomes and observed and reference_steps > 0
                     and proposed['steps'] <= (1-minimum_step_reduction)*reference_steps
                     and proposed['queries'] <= reference_queries)
    result.update(unique_complete_task_gains=gains, regressions_against_reference_union=regressions,
                  gain_with_new_body_execution=gain_execution, cost_gate=cost_gate,
                  same_success_pattern_for_cost_comparison=same_outcomes,
                  native_costs={k: {'steps': v['steps'], 'queries': v['queries']} for k, v in values.items()},
                  step_reduction_vs_lower_cost_reference=reduction,
                  eligible=bool(not regressions and (gain_execution or cost_gate)))
    result['reason'] = ('new_body_complete_task_gain' if not regressions and gain_execution else
                        'new_body_physical_cost_gain' if not regressions and cost_gate else
                        'no_attributed_complete_task_or_cost_gain_without_regression')
    return result
