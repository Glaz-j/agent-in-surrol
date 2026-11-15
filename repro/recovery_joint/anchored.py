"""Empirical context support and baseline-preserving recovery selection.

This is a strong comparator/reliability component, not a safety guarantee or
novelty claim. All effects still concern one intervention followed by the
unmonitored suffix. Full repeated-intervention deployment needs native tests.
The frozen v1 fitting, compiler and experiments are deliberately unchanged.
"""
import textwrap

from repro.program_learning.artifacts import digest, seal, verify_seal
from . import applicability as effect
from .compiler import application, validate_body
from .portfolio import validated_entries

CONTEXT = (0, 3, 4, 7)  # reached, closed jaw, cached holding, arm count / 2
GUARD = ('result is not None and previous is not None and state is not None '
         'and state.arm == arm and budget > 0 and not state.terminated '
         'and not state.truncated and not result.terminated and not result.truncated')


def _leaf(model, x):
    node, path = model['tree'], ''
    while node['kind'] == 'split':
        left = x[node['feature']] <= node['threshold']
        path += 'L' if left else 'R'
        node = node['left' if left else 'right']
    return path, node


def build_support(model, samples, *, min_clusters=2):
    """Bind leaf/context coverage to the exact training evidence and model."""
    effect.validate(model)
    if type(min_clusters) is not int or min_clusters < 2:
        raise ValueError('at least two scene clusters required')
    if digest(samples) != model['samples_sha256']:
        raise ValueError('support evidence differs from fitted evidence')
    params = {k: model['fit'][k] for k in ('max_depth', 'min_leaf_clusters', 'margin')}
    if effect.fit(samples, model['body_sha256'], **params) != model:
        raise ValueError('model is not reconstructed by its bound samples; use the original fitting interpreter')
    groups = {}
    for sample in samples:
        x = effect.observable_features(sample['features'])
        path, _ = _leaf(model, x)
        context = tuple(x[i] for i in CONTEXT)
        groups.setdefault((path, context), set()).add(sample['cluster'])
    rows = [{'path': path, 'context': list(context), 'clusters': len(clusters)}
            for (path, context), clusters in sorted(groups.items())]
    return seal({'schema': 'recovery-leaf-context-support-v1',
                 'model_sha256': model['sha256'], 'body_sha256': model['body_sha256'],
                 'samples_sha256': model['samples_sha256'], 'indices': list(CONTEXT),
                 'min_clusters': min_clusters, 'rows': rows})


def validate_support(model, support):
    effect.validate(model)
    verify_seal(support)
    if (support.get('schema') != 'recovery-leaf-context-support-v1'
            or support.get('model_sha256') != model['sha256']
            or support.get('body_sha256') != model['body_sha256']
            or support.get('samples_sha256') != model['samples_sha256']
            or support.get('indices') != list(CONTEXT)
            or type(support.get('min_clusters')) is not int or support['min_clusters'] < 2):
        raise ValueError('context support binding invalid')
    paths = set()
    def visit(node, path):
        if node['kind'] == 'leaf':
            paths.add(path)
        else:
            visit(node['left'], path+'L')
            visit(node['right'], path+'R')
    visit(model['tree'], '')
    seen = set()
    for row in support['rows']:
        if (set(row) != {'path', 'context', 'clusters'} or row['path'] not in paths
                or type(row['clusters']) is not int or row['clusters'] < 1
                or len(row['context']) != 4
                or any(v not in (0., 1.) for v in row['context'][:3])
                or row['context'][3] not in (.5, 1.)):
            raise ValueError('invalid context coverage row')
        key = (row['path'], tuple(row['context']))
        if key in seen:
            raise ValueError('duplicate context coverage row')
        seen.add(key)
    return support


def prediction(model, support, features):
    validate_support(model, support)
    result = effect.predict(model, features)
    x = effect.observable_features(features)
    path, _ = _leaf(model, x)
    context = [x[i] for i in CONTEXT]
    count = next((r['clusters'] for r in support['rows']
                  if r['path'] == path and r['context'] == context), 0)
    supported = result['supported'] and count >= support['min_clusters']
    return {**result, 'supported': supported,
            'intervene': supported and result['intervene'], 'context_clusters': count}


def _entries(entries, baseline_id):
    bare = []
    for entry in entries:
        if set(entry) != {'id', 'body', 'model', 'support'}:
            raise ValueError('body, model and context support required')
        validate_support(entry['model'], entry['support'])
        bare.append({k: entry[k] for k in ('id', 'body', 'model')})
    validated_entries(bare)
    if baseline_id not in {e['id'] for e in entries}:
        raise ValueError('baseline body must belong to portfolio')
    return sorted(entries, key=lambda e: e['id'])


def choose(entries, features, *, baseline_id, baseline_active):
    """Caller supplies the original baseline guard decision from public context."""
    if type(baseline_active) is not bool:
        raise ValueError('baseline guard must be boolean')
    entries = _entries(entries, baseline_id)
    predictions = {e['id']: prediction(e['model'], e['support'], features) for e in entries}
    base = predictions[baseline_id]
    if baseline_active and not base['supported']:
        return baseline_id
    selected = baseline_id if baseline_active else None
    best = base['mean_effect'] if baseline_active else 0.
    if 0. > best:
        selected, best = None, 0.
    for entry in entries:
        p = predictions[entry['id']]
        if p['intervene'] and p['mean_effect'] > best:
            selected, best = entry['id'], p['mean_effect']
    return selected


def _tree_expression(model, leaf):
    def emit(node, path):
        if node['kind'] == 'leaf':
            return leaf(node, path)
        return ('('+emit(node['left'], path+'L')+' if ('+effect.EXPRESSIONS[node['feature']]
                +') <= '+repr(node['threshold'])+' else '+emit(node['right'], path+'R')+')')
    return emit(model['tree'], '')


def support_expression(model, support):
    validate_support(model, support)
    context = '('+', '.join(effect.EXPRESSIONS[i] for i in CONTEXT)+')'
    def leaf(node, path):
        allowed = tuple(tuple(r['context']) for r in support['rows']
                        if r['path'] == path and r['clusters'] >= support['min_clusters'])
        return '('+context+' in '+repr(allowed)+')'
    b = model['support']
    bounds = [f'({lo-m!r} <= ({expr}) <= {hi+m!r})'
              for expr, lo, hi, m in zip(effect.EXPRESSIONS, b['lower'], b['upper'], b['margins'])]
    return '('+GUARD+' and '+' and '.join(bounds)+' and '+_tree_expression(model, leaf)+')'


def compiled_dispatch(entries, *, baseline_id, baseline_monitor):
    entries = _entries(entries, baseline_id)
    base_index = next(i for i, e in enumerate(entries) if e['id'] == baseline_id)
    supported = [support_expression(e['model'], e['support']) for e in entries]
    values = [_tree_expression(e['model'], lambda n, p: repr(n['mean_effect'])) for e in entries]
    active = '('+GUARD+' and ('+baseline_monitor+'))'
    # Eligibility is first, so unavailable entries cannot beat continuation.
    # Baseline wins ties; otherwise continuation wins zero, then identifier order.
    ranks = ['(True, 0.0, 0, -1)',
             f'({active} and {supported[base_index]}, {values[base_index]}, 1, {base_index})']
    for i, entry in enumerate(entries):
        positive = _tree_expression(entry['model'], lambda n, p: repr(n['intervene']))
        ranks.append(f'({supported[i]} and {positive}, {values[i]}, {-i-1}, {i})')
    choice = (f'({base_index} if ({active} and not {supported[base_index]}) '
              'else max('+', '.join(ranks)+')[3])')
    # Guard before score evaluation: invalid/missing context must short-circuit.
    choice = '('+choice+' if ('+GUARD+') else -1)'
    monitor = '('+choice+' >= 0)'
    code = 'recovery_choice = '+choice+'\n'
    for i, entry in enumerate(entries):
        code += ('if ' if i == 0 else 'elif ')+f'recovery_choice == {i}:\n'
        code += textwrap.indent(entry['body'], '    ')+'\n'
    code += 'return result'
    validate_body(code)
    return {'monitor_expression': monitor, 'repair_body': code,
            'baseline_id': baseline_id, 'baseline_monitor': baseline_monitor,
            'entries': [{'id': e['id'], 'model_sha256': e['model']['sha256'],
                         'support_sha256': e['support']['sha256']} for e in entries],
            'selection': 'retain unsupported active baseline; otherwise strict estimated improvement'}


def compile_portfolio(parent, base, ref, entries, *, baseline_id, candidate_id):
    ordered = _entries(entries, baseline_id)
    baseline = next(e for e in ordered if e['id'] == baseline_id)
    if baseline['body'] != base['pair']['repair_body']:
        raise ValueError('baseline body differs from the preserved base program')
    dispatch = compiled_dispatch(entries, baseline_id=baseline_id,
                                 baseline_monitor=base['pair']['monitor_expression'])
    app = application(parent, base, ref, body=dispatch['repair_body'], candidate_id=candidate_id,
                      fixed_monitor=dispatch['monitor_expression'])
    app['anchored_recovery_portfolio'] = {'dispatch_sha256': digest(dispatch),
                                         'entries': dispatch['entries'],
                                         'baseline_id': baseline_id,
                                         'baseline_monitor': dispatch['baseline_monitor'],
                                         'scope': 'Empirical context support; no policy-improvement guarantee.'}
    return app
