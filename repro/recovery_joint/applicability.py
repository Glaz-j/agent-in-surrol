"""Cluster-balanced effect trees compiled to the existing monitor interface.

The tree is a baseline learning component, not a novelty claim. It uses eight
observable checkpoint features; checkpoint index, task and seed never enter
prediction. It estimates the effect of ONE fresh-state check of ONE body,
followed by the unmonitored source continuation. Deployment with repeated
checks requires separate complete-episode validation.
"""
import math
import re

from repro.program_learning.artifacts import digest, seal, verify_seal

FEATURES = ('reached', 'fraction_cap_used', 'residual_in_action_units', 'closed_jaw',
            'cached_holding', 'cached_age_fraction', 'remaining_fraction', 'two_arm_fraction')
# The source runtime reports nine features. The final gripper-action flag has
# no equivalent argument in pl_monitor, so it is deliberately excluded.
EXPRESSIONS = (
    'float(result.reached)',
    'min(2.0, result.steps_used / max(1, cap))',
    'min(10.0, result.final_dist / max(0.000001, 0.01 * state.world_scale))',
    'float(gripper < 0)',
    'float(previous.holding)',
    'min(1.0, max(0, previous.steps_left - budget) / 50.0)',
    'min(1.0, budget / 50.0)',
    'state.n_arms / 2.0',
)
MARGINS = (0., .2, .5, 0., 0., .1, .15, 0.)


def observable_features(features):
    if len(features) != 9 or any(type(x) not in (float, int) or not math.isfinite(x) for x in features):
        raise ValueError('nine finite native checkpoint features required')
    return [float(x) for x in features[:8]]


def fit(samples, body_sha256, *, max_depth=3, min_leaf_clusters=2, margin=0.):
    if not re.fullmatch('[0-9a-f]{64}', body_sha256):
        raise ValueError('body content digest required')
    if type(max_depth) is not int or not 0 <= max_depth <= 5:
        raise ValueError('tree depth must be 0..5')
    if type(min_leaf_clusters) is not int or min_leaf_clusters < 1:
        raise ValueError('positive minimum cluster count required')
    if type(margin) not in (int, float) or not math.isfinite(margin) or margin < 0:
        raise ValueError('finite nonnegative intervention margin required')
    if not samples or len({s['id'] for s in samples}) != len(samples):
        raise ValueError('nonempty unique evidence samples required')
    counts = {}
    values = []
    for s in samples:
        if (s.get('body_sha256') != body_sha256 or s.get('action') != 'check'
                or s.get('probe_monitor') != 'True'
                or s.get('continuation_policy') != 'none'
                or not s.get('evidence_sha256') or not s.get('cluster')):
            raise ValueError('one body, unconditional fresh-state checks and unmonitored continuation required')
        if type(s['value']) not in (int, float) or not math.isfinite(s['value']):
            raise ValueError('finite whole-continuation effect required')
        counts[s['cluster']] = counts.get(s['cluster'], 0) + 1
        values.append((observable_features(s['features']), float(s['value']), s['cluster']))
    # A scene with many legal points must not dominate one with fewer points.
    rows = [(x, y, cluster, 1. / counts[cluster]) for x, y, cluster in values]

    def stats(data):
        weight = sum(r[3] for r in data)
        mean = sum(r[1]*r[3] for r in data)/weight
        loss = sum(r[3]*(r[1]-mean)**2 for r in data)
        return mean, loss

    def build(data, depth):
        mean, loss = stats(data)
        clusters = {r[2] for r in data}
        positive_clusters = {r[2] for r in data if r[1] > margin}
        leaf = {'kind': 'leaf', 'mean_effect': mean, 'samples': len(data),
                'clusters': len(clusters), 'positive_clusters': len(positive_clusters),
                'intervene': mean > margin and len(positive_clusters) >= min_leaf_clusters}
        if depth >= max_depth or loss <= 1e-14:
            return leaf
        best = None
        for feature in range(len(FEATURES)):
            unique = sorted({r[0][feature] for r in data})
            for a, b in zip(unique, unique[1:]):
                threshold = a/2. + b/2.
                left = [r for r in data if r[0][feature] <= threshold]
                right = [r for r in data if r[0][feature] > threshold]
                if min(len({r[2] for r in left}), len({r[2] for r in right})) < min_leaf_clusters:
                    continue
                split_loss = stats(left)[1] + stats(right)[1]
                key = (split_loss, feature, threshold)
                if split_loss < loss - 1e-12 and (best is None or key < best[0]):
                    best = (key, left, right)
        if best is None:
            return leaf
        (split_loss, feature, threshold), left, right = best
        return {'kind': 'split', 'feature': feature, 'threshold': threshold,
                'left': build(left, depth+1), 'right': build(right, depth+1)}

    lower = [min(r[0][i] for r in rows) for i in range(8)]
    upper = [max(r[0][i] for r in rows) for i in range(8)]
    return seal({'schema': 'recovery-applicability-tree-v1', 'body_sha256': body_sha256,
                 'features': list(FEATURES), 'tree': build(rows, 0),
                 'support': {'lower': lower, 'upper': upper, 'margins': list(MARGINS)},
                 'fit': {'max_depth': max_depth, 'min_leaf_clusters': min_leaf_clusters,
                         'margin': float(margin), 'samples': len(samples), 'clusters': len(counts)},
                 'samples_sha256': digest(samples),
                 'unsupported_behavior': 'continue',
                 'scope': 'Cluster-balanced paired single-check effects; empirical support only. '
                          'No population guarantee or repeated-intervention validation.'})


def validate(model):
    verify_seal(model)
    if (model.get('schema') != 'recovery-applicability-tree-v1'
            or model.get('features') != list(FEATURES)
            or model.get('unsupported_behavior') != 'continue'
            or not re.fullmatch('[0-9a-f]{64}', model.get('body_sha256', ''))):
        raise ValueError('unsupported applicability model')
    bounds = model['support']
    if set(bounds) != {'lower', 'upper', 'margins'} or any(len(bounds[k]) != 8 for k in bounds):
        raise ValueError('feature support dimensions differ')
    for lo, hi, margin in zip(bounds['lower'], bounds['upper'], bounds['margins']):
        if (any(type(v) not in (float, int) or not math.isfinite(v) for v in (lo, hi, margin))
                or lo > hi or margin < 0):
            raise ValueError('invalid applicability support')

    def visit(node, depth):
        if depth > 5:
            raise ValueError('tree exceeds compiled depth limit')
        if node['kind'] == 'leaf':
            if type(node['intervene']) is not bool or not math.isfinite(node['mean_effect']):
                raise ValueError('invalid leaf')
        elif node['kind'] == 'split':
            if (type(node['feature']) is not int or not 0 <= node['feature'] < 8
                    or type(node['threshold']) not in (int, float) or not math.isfinite(node['threshold'])):
                raise ValueError('invalid feature split')
            visit(node['left'], depth+1)
            visit(node['right'], depth+1)
        else:
            raise ValueError('unknown tree node')
    visit(model['tree'], 0)
    return model


def predict(model, features):
    validate(model)
    x = observable_features(features)
    b = model['support']
    if not all(lo-m <= v <= hi+m for v, lo, hi, m in zip(x, b['lower'], b['upper'], b['margins'])):
        return {'supported': False, 'intervene': False, 'mean_effect': None}
    node = model['tree']
    while node['kind'] == 'split':
        node = node['left' if x[node['feature']] <= node['threshold'] else 'right']
    return {'supported': True, 'intervene': node['intervene'], 'mean_effect': node['mean_effect']}


def monitor_expression(model):
    """Compile to public pl_monitor arguments without a new native executor."""
    validate(model)
    def emit(node):
        if node['kind'] == 'leaf':
            return repr(node['intervene'])
        return ('('+emit(node['left'])+' if ('+EXPRESSIONS[node['feature']]+') <= '
                +repr(node['threshold'])+' else '+emit(node['right'])+')')
    b = model['support']
    support = [f'({lo-m!r} <= ({expr}) <= {hi+m!r})'
               for expr, lo, hi, m in zip(EXPRESSIONS, b['lower'], b['upper'], b['margins'])]
    guard = ('result is not None and previous is not None and state is not None '
             'and state.arm == arm and budget > 0 and not state.terminated '
             'and not state.truncated and not result.terminated and not result.truncated')
    return 'bool('+guard+' and '+' and '.join(support)+' and '+emit(model['tree'])+')'
