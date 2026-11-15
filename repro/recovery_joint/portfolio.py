"""Use the same state-dependent body selector for fixed and generated libraries.

This avoids weakening the fixed-library comparator to one globally selected
behavior. Every body has its own paired-effect model; deployment selects the
highest positive supported estimate, with identifier order breaking exact ties.
The estimates still require independent full-episode calibration.
"""
import re
import textwrap

from repro.program_learning.artifacts import digest
from .applicability import EXPRESSIONS, monitor_expression, predict, validate
from .compiler import application, body_digest, validate_body


def validated_entries(entries):
    if not isinstance(entries, list) or not 1 <= len(entries) <= 4:
        raise ValueError('one to four recovery bodies required')
    ids = []
    for entry in entries:
        if set(entry) != {'id', 'body', 'model'} or not re.fullmatch('[a-z][a-z0-9_]{0,39}', entry['id']):
            raise ValueError('invalid recovery portfolio entry')
        validate_body(entry['body'])
        validate(entry['model'])
        if body_digest(entry['body']) != entry['model']['body_sha256']:
            raise ValueError('portfolio body/model mismatch')
        ids.append(entry['id'])
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate portfolio identifier')
    return sorted(entries, key=lambda e: e['id'])


def choose(entries, features):
    ranked = []
    for entry in validated_entries(entries):
        prediction = predict(entry['model'], features)
        if prediction['supported'] and prediction['intervene']:
            ranked.append((-prediction['mean_effect'], entry['id']))
    return min(ranked)[1] if ranked else None


def score_expression(model):
    validate(model)
    def emit(node):
        if node['kind'] == 'leaf':
            return repr(node['mean_effect'])
        return ('('+emit(node['left'])+' if ('+EXPRESSIONS[node['feature']]+') <= '
                +repr(node['threshold'])+' else '+emit(node['right'])+')')
    # Only eligible positive effects compete; -1 denotes abstention, not a
    # predicted effect for an unsupported state.
    return '('+emit(model['tree'])+' if '+monitor_expression(model)+' else -1.0)'


def compiled_dispatch(entries):
    entries = validated_entries(entries)
    monitor = 'bool('+' or '.join('('+monitor_expression(e['model'])+')' for e in entries)+')'
    code = 'recovery_scores = ['+', '.join(score_expression(e['model']) for e in entries)+']\n'
    for index, entry in enumerate(entries):
        code += ('if ' if index == 0 else 'elif ')+f'recovery_scores[{index}] > 0 and recovery_scores[{index}] == max(recovery_scores):\n'
        code += textwrap.indent(entry['body'], '    ')+'\n'
    code += 'return result'
    validate_body(code)
    return {'monitor_expression': monitor, 'repair_body': code,
            'entries': [{'id': e['id'], 'body_sha256': body_digest(e['body']),
                         'model_sha256': e['model']['sha256']} for e in entries],
            'selection': 'highest positive supported paired effect; exact ties use identifier order'}


def compile_portfolio(parent, base, ref, entries, *, candidate_id):
    dispatch = compiled_dispatch(entries)
    app = application(parent, base, ref, body=dispatch['repair_body'], candidate_id=candidate_id,
                      fixed_monitor=dispatch['monitor_expression'])
    app['recovery_portfolio'] = {'entries': dispatch['entries'], 'selection': dispatch['selection'],
                                 'dispatch_sha256': digest(dispatch),
                                 'scope': 'Same compiler/selection rule for fixed-library and generated-body arms.'}
    return app
