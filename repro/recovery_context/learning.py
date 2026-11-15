"""One cluster-balanced learner for the three representation controls.

Uses the existing paired complete-continuation utility, depth and cluster
weighting. Extra information does not grant extra training episodes or trees.
Baseline retention is empirical and has no policy-improvement guarantee.
"""
import math
import re

from repro.program_learning.artifacts import digest, seal, verify_seal
from repro.recovery_joint.anchored import GUARD
from .representation import schema, expressions


def categorical_indices(mode):
    return [0, 3, 4, 7] + (list(range(17, len(schema(mode)[0]))) if mode == 'continuation' else [])


def _leaf(tree, values):
    node, path = tree, ''
    while node['kind'] == 'split':
        left = values[node['feature']] <= node['threshold']
        node = node['left' if left else 'right']
        path += 'L' if left else 'R'
    return path, node


def fit(samples, mode, body_sha256, *, max_depth=3, min_leaf_clusters=2, margin=0.):
    names, margins = schema(mode)
    if (not re.fullmatch('[0-9a-f]{64}', body_sha256)
            or type(max_depth) is not int or not 0 <= max_depth <= 5
            or type(min_leaf_clusters) is not int or min_leaf_clusters < 2
            or type(margin) not in (int, float) or not math.isfinite(margin) or margin < 0):
        raise ValueError('invalid context-effect fit configuration')
    if not samples or len({s['id'] for s in samples}) != len(samples):
        raise ValueError('nonempty unique samples required')
    counts, values = {}, []
    for s in samples:
        if (s.get('body_sha256') != body_sha256 or s.get('action') != 'check'
                or s.get('probe_monitor') != 'True' or s.get('continuation_policy') != 'none'
                or not s.get('evidence_sha256') or not s.get('cluster')
                or s.get('representation_mode') != mode):
            raise ValueError('exact-body unconditional paired continuation labels required')
        x, y = s['context_features'], s['value']
        if (len(x) != len(names) or any(type(v) not in (float, int) or not math.isfinite(v) for v in x)
                or type(y) not in (float, int) or not math.isfinite(y)):
            raise ValueError('finite features and outcome required')
        counts[s['cluster']] = counts.get(s['cluster'], 0) + 1
        values.append(([float(v) for v in x], float(y), s['cluster']))
    rows = [(x, y, cluster, 1./counts[cluster]) for x, y, cluster in values]

    def stats(data):
        weight = sum(r[3] for r in data)
        mean = sum(r[1]*r[3] for r in data)/weight
        return mean, sum(r[3]*(r[1]-mean)**2 for r in data)

    def build(data, depth):
        mean, loss = stats(data)
        clusters = {r[2] for r in data}
        positive = {r[2] for r in data if r[1] > margin}
        node = {'kind': 'leaf', 'mean_effect': mean, 'samples': len(data),
                'clusters': len(clusters), 'positive_clusters': len(positive),
                'intervene': mean > margin and len(positive) >= min_leaf_clusters}
        if depth >= max_depth or loss <= 1e-14:
            return node
        best = None
        for feature in range(len(names)):
            unique = sorted({r[0][feature] for r in data})
            for a, b in zip(unique, unique[1:]):
                threshold = a/2.+b/2.
                left = [r for r in data if r[0][feature] <= threshold]
                right = [r for r in data if r[0][feature] > threshold]
                if min(len({r[2] for r in left}), len({r[2] for r in right})) < min_leaf_clusters:
                    continue
                split_loss = stats(left)[1]+stats(right)[1]
                key = (split_loss, feature, threshold)
                if split_loss < loss-1e-12 and (best is None or key < best[0]):
                    best = key, left, right
        if best is None:
            return node
        (_, feature, threshold), left, right = best
        return {'kind': 'split', 'feature': feature, 'threshold': threshold,
                'left': build(left, depth+1), 'right': build(right, depth+1)}

    tree = build(rows, 0)
    indices, groups = categorical_indices(mode), {}
    for x, y, cluster, weight in rows:
        path, _ = _leaf(tree, x)
        groups.setdefault((path, tuple(x[i] for i in indices)), set()).add(cluster)
    return seal({'schema': 'recovery-context-effect-tree-v1', 'mode': mode, 'features': names,
                 'body_sha256': body_sha256, 'samples_sha256': digest(samples), 'tree': tree,
                 'fit': {'max_depth': max_depth, 'min_leaf_clusters': min_leaf_clusters,
                         'margin': float(margin), 'samples': len(samples), 'clusters': len(counts)},
                 'support': {'lower': [min(r[0][i] for r in rows) for i in range(len(names))],
                             'upper': [max(r[0][i] for r in rows) for i in range(len(names))],
                             'margins': margins, 'context_indices': indices,
                             'groups': [{'path': path, 'context': list(context), 'clusters': len(clusters)}
                                        for (path, context), clusters in sorted(groups.items())]},
                 'unsupported_behavior': 'retain_baseline_guard',
                 'scope': 'Matched tree capacity and scene-cluster weighting across representation controls. '
                          'Single-intervention utility; repeated deployment requires separate native evaluation.'})


def validate(model):
    verify_seal(model)
    names, margins = schema(model['mode'])
    if (model['schema'] != 'recovery-context-effect-tree-v1' or model['features'] != names
            or model['unsupported_behavior'] != 'retain_baseline_guard'
            or not re.fullmatch('[0-9a-f]{64}', model['body_sha256'])
            or not re.fullmatch('[0-9a-f]{64}', model['samples_sha256'])):
        raise ValueError('invalid context-effect model')
    support = model['support']
    if (support['margins'] != margins or support['context_indices'] != categorical_indices(model['mode'])
            or len(support['lower']) != len(names) or len(support['upper']) != len(names)):
        raise ValueError('context support dimensions differ')
    for a, b in zip(support['lower'], support['upper']):
        if any(type(v) not in (float, int) or not math.isfinite(v) for v in (a, b)) or a > b:
            raise ValueError('invalid empirical support bounds')
    paths = set()
    def visit(node, depth, path):
        if depth > 5:
            raise ValueError('context tree exceeds depth limit')
        if node['kind'] == 'leaf':
            if type(node['intervene']) is not bool or not math.isfinite(node['mean_effect']):
                raise ValueError('invalid effect leaf')
            paths.add(path)
        elif node['kind'] == 'split':
            if (type(node['feature']) is not int or not 0 <= node['feature'] < len(names)
                    or not math.isfinite(node['threshold'])):
                raise ValueError('invalid context split')
            visit(node['left'], depth+1, path+'L')
            visit(node['right'], depth+1, path+'R')
        else:
            raise ValueError('unknown context node')
    visit(model['tree'], 0, '')
    seen = set()
    for group in support['groups']:
        key = (group['path'], tuple(group['context']))
        if (key in seen or group['path'] not in paths or len(group['context']) != len(support['context_indices'])
                or any(type(v) not in (float, int) or not math.isfinite(v) for v in group['context'])
                or type(group['clusters']) is not int or group['clusters'] < 1):
            raise ValueError('invalid leaf context coverage')
        seen.add(key)
    return model


def predict(model, values, *, baseline_active):
    validate(model)
    if (type(baseline_active) is not bool or len(values) != len(model['features'])
            or any(type(v) not in (float, int) or not math.isfinite(v) for v in values)):
        raise ValueError('finite context vector and boolean baseline decision required')
    support = model['support']
    path, node = _leaf(model['tree'], values)
    context = [values[i] for i in support['context_indices']]
    clusters = next((g['clusters'] for g in support['groups'] if g['path'] == path and g['context'] == context), 0)
    supported = (clusters >= model['fit']['min_leaf_clusters']
                 and all(a-m <= v <= b+m for v, a, b, m in
                         zip(values, support['lower'], support['upper'], support['margins'])))
    decision = baseline_active if not supported else (node['mean_effect'] >= 0 if baseline_active else node['intervene'])
    return {'supported': supported, 'context_clusters': clusters, 'mean_effect': node['mean_effect'],
            'intervene': decision}


def monitor_expression(model, context, baseline_monitor):
    validate(model)
    expr = expressions(model['mode'], context)
    support = model['support']
    categorical = '('+', '.join(expr[i] for i in support['context_indices'])+')'
    def leaf(node, path):
        allowed = tuple(tuple(g['context']) for g in support['groups'] if g['path'] == path
                        and g['clusters'] >= model['fit']['min_leaf_clusters'])
        decision = '('+repr(node['mean_effect'] >= 0)+' if ('+baseline_monitor+') else '+repr(node['intervene'])+')'
        return '('+decision+' if '+categorical+' in '+repr(allowed)+' else ('+baseline_monitor+'))'
    def emit(node, path):
        if node['kind'] == 'leaf':
            return leaf(node, path)
        return '('+emit(node['left'], path+'L')+' if ('+expr[node['feature']]+') <= '+repr(node['threshold'])+' else '+emit(node['right'], path+'R')+')'
    bounds = ' and '.join(f'({lo-m!r} <= ({e}) <= {hi+m!r})'
                          for e, lo, hi, m in zip(expr, support['lower'], support['upper'], support['margins']))
    return 'bool('+GUARD+' and ('+emit(model['tree'], '')+' if ('+bounds+') else ('+baseline_monitor+')))'
