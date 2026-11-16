"""Descriptive paired binary uncertainty; no automatic noninferiority claim."""
from __future__ import annotations

import math


def binomial_cdf(k, n, probability):
    return sum(math.comb(n, i) * probability**i * (1 - probability)**(n - i) for i in range(k + 1))


def clopper_pearson(k, n, alpha=.05):
    if not (0 <= k <= n and n > 0 and 0 < alpha < 1):
        raise ValueError('invalid binomial interval inputs')
    def inverse_cdf(cut, target):
        lo, hi = 0., 1.
        for _ in range(80):
            mid = (lo + hi) / 2
            if binomial_cdf(cut, n, mid) > target:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    lower = 0. if k == 0 else inverse_cdf(k - 1, 1 - alpha / 2)
    upper = 1. if k == n else inverse_cdf(k, alpha / 2)
    return [lower, upper]


def paired_binary(pairs, native_key, candidate_key):
    n = len(pairs)
    if not n or any(type(p[k]) is not bool for p in pairs for k in (native_key, candidate_key)):
        raise ValueError('binary outcomes must be observed booleans')
    losses = sum(p[native_key] and not p[candidate_key] for p in pairs)
    gains = sum(p[candidate_key] and not p[native_key] for p in pairs)
    # Each marginal interval has error <= .025; their joint coverage is >= .95.
    loss_ci, gain_ci = (clopper_pearson(k, n, alpha=.025) for k in (losses, gains))
    return {'n': n, 'losses': losses, 'gains': gains,
            'risk_difference_low_minus_high': (gains - losses) / n,
            'conservative_95_interval': [gain_ci[0] - loss_ci[1], gain_ci[1] - loss_ci[0]],
            'one_sided_95_upper_new_loss_rate': clopper_pearson(losses, n, alpha=.1)[1],
            'binomial_assumption_required': True, 'formal_noninferiority_established': False}
