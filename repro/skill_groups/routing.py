"""Argument-aware competence shared across program spellings and group keys."""
import math
import numpy as np

from repro.program_learning.artifacts import seal, digest

FEATURES = ('holding', 'remaining_fraction', 'goal_distance', 'incoming_target_distance', 'incoming_height_delta',
            'incoming_closed_gripper', 'close_command', 'arm_count', 'move', 'grip', 'both',
            'group_action_count', 'group_has_grip', 'group_has_both', 'ecm', 'incoming_step_budget')
DIM = len(FEATURES)
MARGINS = (0., .15, .3, .3, .3, 0., 0., 0., 0., 0., 0., .125, 0., 0., 0., .15)


def fit_router(samples, *, min_clusters=2):
    if type(min_clusters) is not int or min_clusters < 2: raise ValueError('at least two scene clusters')
    if len({s['id'] for s in samples}) != len(samples): raise ValueError('duplicate group intervention')
    models, diagnostics = {}, {}
    for version in sorted({s['version'] for s in samples}):
        rows = [s for s in samples if s['version'] == version]
        if not isinstance(version, str) or version == 'original': raise ValueError('non-original stable version id required')
        scopes = {s['scope'] for s in rows}
        if len(scopes) != 1 or not scopes <= {'psm', 'ecm'}: raise ValueError('version mixes native interfaces')
        if any(len(s['features']) != DIM or not s.get('cluster') or not s.get('evidence_sha256') for s in rows):
            raise ValueError('incomplete paired group evidence')
        X = np.array([[1., *s['features']] for s in rows]); y = np.array([s['value'] for s in rows])
        if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)): raise ValueError('nonfinite group evidence')
        clusters = {s['cluster'] for s in rows}
        diagnostic = {'samples': len(rows), 'scene_clusters': len(clusters), 'supported': len(clusters) >= min_clusters}
        diagnostics[version] = diagnostic
        if not diagnostic['supported']: continue
        counts = {c: sum(r['cluster'] == c for r in rows) for c in clusters}
        w = np.array([1/counts[r['cluster']] for r in rows])
        penalty = np.eye(DIM+1); penalty[0, 0] = 1e-6
        coefficients = np.linalg.solve(X.T@(w[:, None]*X)+penalty, X.T@(w*y))
        models[version] = {'scope': next(iter(scopes)), 'coefficients': coefficients.tolist(),
            'lower': X[:, 1:].min(axis=0).tolist(), 'upper': X[:, 1:].max(axis=0).tolist(), 'margins': list(MARGINS),
            'samples': len(rows), 'scene_clusters': len(clusters)}
        diagnostic.update(positive_values=int(sum(y > 0)), weighted_mse=float(sum(w*(X@coefficients-y)**2)/sum(w)))
    return seal({'schema': 'argument-aware-group-competence-v1', 'features': list(FEATURES), 'models': models,
        'diagnostics': diagnostics, 'samples_sha256': digest(samples),
        'scope': 'paired group-version utility effects with scene weighting and support abstention; global per-version models do not match task or canonical program keys'})


def validate_policy(policy, versions):
    if len(versions) > 8 or len({v['id'] for v in versions}) != len(versions): raise ValueError('at most eight unique versions')
    known = {v['id']: v for v in versions}
    if 'original' in known: raise ValueError('reserved original version id')
    policy = policy or {'kind': 'none'}
    if type(policy) is not dict or policy.get('kind') not in ('none', 'fixed', 'probe', 'learned'): raise ValueError('group policy kind')
    kind = policy['kind']
    if kind == 'none':
        if set(policy) != {'kind'}: raise ValueError('none group policy fields')
    elif kind in ('fixed', 'probe'):
        if set(policy) != ({'kind', 'version'} | ({'index'} if kind == 'probe' else set())): raise ValueError('group policy fields')
        if policy['version'] != 'original' and policy['version'] not in known: raise ValueError('unknown group version')
        if kind == 'probe' and (type(policy['index']) is not int or policy['index'] < 0): raise ValueError('group probe index')
    else:
        if set(policy) != {'kind', 'models', 'threshold'} or type(policy['models']) is not dict or type(policy['threshold']) not in (int, float) or not math.isfinite(policy['threshold']):
            raise ValueError('learned group policy fields')
        for version, model in policy['models'].items():
            if version not in known or model['scope'] != known[version]['scope']: raise ValueError('competence scope/version differs')
            if set(model) != {'scope', 'coefficients', 'lower', 'upper', 'margins', 'samples', 'scene_clusters'}: raise ValueError('competence fields')
            if any(len(model[k]) != (DIM+1 if k == 'coefficients' else DIM) for k in ('coefficients', 'lower', 'upper', 'margins')): raise ValueError('competence dimensions')
            if any(type(x) not in (int, float) or not math.isfinite(x) for k in ('coefficients', 'lower', 'upper', 'margins') for x in model[k]): raise ValueError('nonfinite competence')
            if any(lo > hi or margin < 0 for lo, hi, margin in zip(model['lower'], model['upper'], model['margins'])): raise ValueError('competence bounds')
            if type(model['scene_clusters']) is not int or model['scene_clusters'] < 2 or type(model['samples']) is not int or model['samples'] < model['scene_clusters']: raise ValueError('insufficient competence support')
    return policy


def choose_version(policy, scope, features, index, version_scopes):
    kind = policy['kind']
    selected = 'original'
    if kind == 'fixed' or kind == 'probe' and index == policy['index']: selected = policy['version']
    elif kind == 'learned' and features is not None:
        if len(features) != DIM or any(not math.isfinite(x) for x in features): return 'original'
        best = policy['threshold']
        for version, model in sorted(policy['models'].items()):
            if model['scope'] != scope: continue
            if not all(lo-margin <= x <= hi+margin for x, lo, hi, margin in zip(features, model['lower'], model['upper'], model['margins'])): continue
            value = model['coefficients'][0]+sum(b*x for b, x in zip(model['coefficients'][1:], features))
            if value > best: selected, best = version, value
    return selected if version_scopes.get(selected) == scope else 'original'
