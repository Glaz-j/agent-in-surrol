"""Selection with explicit observed silent-failure counts and unknown rejection."""
from repro.monitor_factorial.learning import fitness
from .evidence import risk_summary


def select(scores, risks):
    if set(scores) != set(risks): raise ValueError('score/risk coverage differs')
    eligible = [k for k in scores if scores[k]['eligible'] and risks[k]['unknown'] == 0]
    return min(eligible, key=lambda k: (-scores[k]['successes'], scores[k]['regressions'],
               risks[k]['silent_failures'], -scores[k]['utility'], k)) if eligible else None


def calibrate(out, candidates, reference):
    scores = {str(t): fitness(rows, reference) for t, rows in candidates.items()}
    risks = {str(t): risk_summary(out, rows) for t, rows in candidates.items()}
    reference_risk = risk_summary(out, reference)
    reference_valid = fitness(reference, reference)['eligible'] and reference_risk['unknown'] == 0
    eligible = {k: v for k, v in scores.items() if reference_valid and v['regressions'] == 0
                and risks[k]['unknown'] == 0 and risks[k]['silent_failures'] <= reference_risk['silent_failures']}
    selected = select(eligible, {k: risks[k] for k in eligible})
    return {'threshold': float(selected) if selected is not None else None,
            'fallback': 'fixed_check' if selected is None else None, 'scores': scores, 'risks': risks,
            'reference_valid': reference_valid, 'reference_risk': reference_risk,
            'scope': 'independent calibration with no observed success regression and no increased silent-failure count; not population safety'}
