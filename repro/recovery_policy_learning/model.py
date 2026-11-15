"""Cluster-balanced effect trees for policy-relative, fresh-check labels.

The tree and baseline retention are comparators, not novelty claims. The extra
feature is the controller's own consumed recovery count, not task/seed identity.
Training targets and prefix distributions are separate experimental factors.
"""
import math
import re

from repro.program_learning.artifacts import digest, seal, verify_seal
from repro.recovery_joint.applicability import FEATURES as OLD_FEATURES, MARGINS as OLD_MARGINS, observable_features

FEATURES = (*OLD_FEATURES, 'repair_invocations_used_fraction')
MARGINS = (*OLD_MARGINS, 0.)
CONTEXT = (0, 3, 4, 7, 8)
CONTRACT_KEYS = ('prefix_policy', 'suffix_policy', 'baseline_body_sha256', 'baseline_monitor')


def features(checkpoint_features, repair_invocations_before):
    if type(repair_invocations_before) is not int or not 0 <= repair_invocations_before <= 2:
        raise ValueError('native recovery invocation count required')
    return [*observable_features(checkpoint_features), repair_invocations_before/2.]


def fit(samples, body_sha256, *, max_depth=3, min_leaf_clusters=2, margin=0.):
    if not isinstance(body_sha256, str) or not re.fullmatch('[0-9a-f]{64}', body_sha256):
        raise ValueError('body digest required')
    if (type(max_depth) is not int or not 0 <= max_depth <= 5
            or type(min_leaf_clusters) is not int or min_leaf_clusters < 2
            or type(margin) not in (int, float) or not math.isfinite(margin) or margin < 0):
        raise ValueError('invalid fitting parameters')
    if not samples or len({s['id'] for s in samples}) != len(samples):
        raise ValueError('nonempty unique samples required')
    contract = {k: samples[0][k] for k in CONTRACT_KEYS}
    if (contract['prefix_policy'] not in ('none', 'simple') or contract['suffix_policy'] not in ('none', 'simple')
            or not re.fullmatch('[0-9a-f]{64}', contract['baseline_body_sha256']) or not contract['baseline_monitor']):
        raise ValueError('explicit baseline policy required')
    values, counts = [], {}
    for sample in samples:
        if (sample.get('schema') != 'recovery-policy-relative-label-v1' or sample.get('split') != 'development'
                or sample.get('phase') != 'train' or sample.get('body_sha256') != body_sha256
                or sample.get('action') != 'check' or sample.get('probe_monitor') != 'True'
                or sample.get('continuation_policy') != 'policy-relative-'+contract['suffix_policy']
                or any(sample.get(k) != v for k, v in contract.items())
                or not sample.get('cluster') or not sample.get('evidence_sha256')):
            raise ValueError('one body and policy contract, fresh development evidence required')
        if (type(sample['value']) not in (float, int) or not math.isfinite(sample['value'])
                or sample['repair_invocations_before'] == 2
                or (contract['prefix_policy'] == 'none' and sample['repair_invocations_before'] != 0)):
            raise ValueError('finite effect of an available recovery required')
        x = features(sample['features'], sample['repair_invocations_before'])
        values.append((x, float(sample['value']), sample['cluster']))
        counts[sample['cluster']] = counts.get(sample['cluster'], 0)+1
    rows = [(x, y, cluster, 1./counts[cluster]) for x, y, cluster in values]

    def statistics(data):
        weight = sum(r[3] for r in data)
        mean = sum(r[1]*r[3] for r in data)/weight
        return mean, sum(r[3]*(r[1]-mean)**2 for r in data)

    def build(data, depth):
        mean, loss = statistics(data)
        contexts = {}
        for x, y, cluster, weight in data:
            contexts.setdefault(tuple(x[i] for i in CONTEXT), set()).add(cluster)
        positive = len({r[2] for r in data if r[1] > margin})
        leaf = {'kind': 'leaf', 'mean_effect': mean, 'samples': len(data),
                'clusters': len({r[2] for r in data}), 'positive_clusters': positive,
                'intervene': mean > margin and positive >= min_leaf_clusters,
                'contexts': [list(c) for c, groups in sorted(contexts.items()) if len(groups) >= min_leaf_clusters]}
        if depth >= max_depth or loss <= 1e-14:
            return leaf
        best = None
        for feature in range(len(FEATURES)):
            unique = sorted({r[0][feature] for r in data})
            for a, b in zip(unique, unique[1:]):
                threshold = a/2.+b/2.
                left = [r for r in data if r[0][feature] <= threshold]
                right = [r for r in data if r[0][feature] > threshold]
                if min(len({r[2] for r in group}) for group in (left, right)) < min_leaf_clusters:
                    continue
                split_loss = statistics(left)[1]+statistics(right)[1]
                key = (split_loss, feature, threshold)
                if split_loss < loss-1e-12 and (best is None or key < best[0]):
                    best = (key, left, right)
        if best is None:
            return leaf
        (_, feature, threshold), left, right = best
        return {'kind': 'split', 'feature': feature, 'threshold': threshold,
                'left': build(left, depth+1), 'right': build(right, depth+1)}

    return seal({'schema': 'recovery-policy-relative-tree-v1', 'body_sha256': body_sha256,
                 'contract': contract, 'features': list(FEATURES), 'tree': build(rows, 0),
                 'support': {'lower': [min(r[0][i] for r in rows) for i in range(9)],
                             'upper': [max(r[0][i] for r in rows) for i in range(9)], 'margins': list(MARGINS)},
                 'fit': {'max_depth': max_depth, 'min_leaf_clusters': min_leaf_clusters, 'margin': float(margin),
                         'samples': len(samples), 'clusters': len(counts)}, 'samples_sha256': digest(samples),
                 'scope': 'Empirical complete-task effects under the bound continuation policy. '
                          'Deployment changes that policy and requires independent native validation.'})


def validate(model):
    verify_seal(model)
    if (model['schema'] != 'recovery-policy-relative-tree-v1' or model['features'] != list(FEATURES)
            or not re.fullmatch('[0-9a-f]{64}', model['body_sha256'])
            or set(model['contract']) != set(CONTRACT_KEYS)
            or any(model['contract'][k] not in ('none', 'simple') for k in ('prefix_policy', 'suffix_policy'))):
        raise ValueError('policy-relative model contract differs')
    bounds = model['support']
    if set(bounds) != {'lower', 'upper', 'margins'} or any(len(v) != 9 for v in bounds.values()):
        raise ValueError('nine observable feature bounds required')
    for lo, hi, margin in zip(bounds['lower'], bounds['upper'], bounds['margins']):
        if any(type(x) not in (int, float) or not math.isfinite(x) for x in (lo, hi, margin)) or lo > hi or margin < 0:
            raise ValueError('invalid support bounds')
    def visit(node, depth):
        if depth > 5:
            raise ValueError('tree depth exceeds limit')
        if node['kind'] == 'leaf':
            if not math.isfinite(node['mean_effect']) or type(node['intervene']) is not bool:
                raise ValueError('invalid effect leaf')
            for context in node['contexts']:
                if (len(context) != 5 or any(x not in (0., 1.) for x in context[:3])
                        or context[3] not in (.5, 1.) or context[4] not in (0., .5)):
                    raise ValueError('invalid supported context')
        elif node['kind'] == 'split':
            if (type(node['feature']) is not int or not 0 <= node['feature'] < 9
                    or not math.isfinite(node['threshold'])):
                raise ValueError('invalid split')
            visit(node['left'], depth+1)
            visit(node['right'], depth+1)
        else:
            raise ValueError('unknown tree node')
    visit(model['tree'], 0)
    return model


def packed(model):
    validate(model)
    return {'tree': model['tree'], 'support': model['support']}


def pl_policy_predict(model, x):
    """The exact same bounded numerical function is embedded in native code."""
    bounds = model['support']
    supported = True
    for i in range(9):
        if x[i] < bounds['lower'][i]-bounds['margins'][i] or x[i] > bounds['upper'][i]+bounds['margins'][i]:
            supported = False
    node = model['tree']
    for depth in range(6):
        if node['kind'] == 'leaf':
            break
        node = node['left'] if x[node['feature']] <= node['threshold'] else node['right']
    context = [x[0], x[3], x[4], x[7], x[8]]
    supported = bool(supported and context in node['contexts'])
    return {'supported': supported, 'intervene': bool(supported and node['intervene']), 'mean_effect': node['mean_effect']}


def pl_policy_choose(models, x, baseline_index, baseline_active):
    """Retain unsupported active baseline; otherwise select an estimated gain."""
    if x[8] >= 1.:
        return -1
    predictions = [pl_policy_predict(model, x) for model in models]
    base = predictions[baseline_index]
    if baseline_active and not base['supported']:
        return baseline_index
    selected = baseline_index if baseline_active else -1
    best = base['mean_effect'] if baseline_active else 0.
    if best < 0.:
        selected, best = -1, 0.
    for index in range(len(predictions)):
        prediction = predictions[index]
        if prediction['intervene'] and prediction['mean_effect'] > best:
            selected, best = index, prediction['mean_effect']
    return selected
