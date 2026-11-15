"""Whole-controller expansion gates; failures cannot be cost improvements."""


def compare(rows, baseline):
    if set(rows) != set(baseline) or not rows: raise ValueError('complete matched case sets required')
    valid = all(r['valid'] for r in rows.values()) and all(r['valid'] for r in baseline.values())
    gains = [c for c in rows if rows[c]['valid'] and rows[c]['success'] and baseline[c]['valid'] and not baseline[c]['success']]
    losses = [c for c in rows if baseline[c]['valid'] and baseline[c]['success'] and not (rows[c]['valid'] and rows[c]['success'])]
    common = [c for c in rows if rows[c]['valid'] and baseline[c]['valid'] and rows[c]['success'] and baseline[c]['success']]
    costs = {name: {key: sum(group[c][key] for c in common) for key in ('steps', 'queries')}
             for name, group in (('candidate', rows), ('baseline', baseline))}
    a, b = costs['candidate'], costs['baseline']
    saving = bool(common and ((b['steps'] > 0 and a['steps'] <= .9*b['steps'] and a['queries'] <= b['queries'])
                             or (b['queries'] > 0 and a['queries'] <= .9*b['queries'] and a['steps'] <= b['steps'])))
    return {'all_cases_valid': valid, 'gains': gains, 'regressions': losses,
            'paired_success_cases': common, 'paired_success_costs': costs,
            'ten_percent_paired_success_saving': saving,
            'transfer_screen_warranted': bool(valid and not losses and (gains or saving))}
