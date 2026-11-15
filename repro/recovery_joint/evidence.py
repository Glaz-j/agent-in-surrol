"""Bind paired labels to an unconditional fresh-state recovery-body probe.

The enclosing study must also audit native dispatch, receipts and accounting.
These checks establish the additional training semantics, not a replacement for
that execution audit.
"""
import ast
from pathlib import Path

from repro.program_learning.artifacts import read
from scripts.run_monitor_factorial import NONE, sample
from .compiler import body_digest


def training_contract(app, body):
    info = app.get('joint_recovery', {})
    if (info.get('body_sha256') != body_digest(body)
            or info.get('fixed_monitor') != 'True' or info.get('applicability_sha256') is not None):
        raise ValueError('training requires this exact body under an unconditional fresh-state check')
    header = ast.parse(app['program']['candidate']['cells'][0]['code'])
    monitors = [n for n in header.body if isinstance(n, ast.FunctionDef) and n.name == 'pl_monitor']
    expected = ast.dump(ast.parse('return bool(True)').body[0], include_attributes=False)
    if (len(monitors) != 1 or len(monitors[0].body) != 1
            or ast.dump(monitors[0].body[0], include_attributes=False) != expected):
        raise ValueError('compiled training monitor is not unconditional')
    return info['body_sha256']


def paired_label(out, case, app, body, point, control, probe):
    """Return a complete-continuation effect or an explicit exclusion.

    The probe policy invokes check at one point and continues elsewhere. The
    paired control runs the same compiled program with no intervention. A direct
    repair is not interchangeable because it receives cached rather than fresh
    state. Keep excluded/failed rows in the paid experiment ledger.
    """
    out = Path(out)
    h = training_contract(app, body)
    policies = (NONE, {'kind': 'probe', 'checkpoint': point['index'], 'action': 'check', 'max_model_calls': 0})
    for row, expected in zip((control, probe), policies):
        directory = (out/row['result_path']).parent
        job = read(directory.parent/(directory.name+'-job.json'))
        if (job['program'] != app['program'] or job['policy'] != expected
                or job['case']['seed'] != case['seed'] or job['scenario_parameters'] != case['parameters']):
            raise ValueError('paired body, intervention policy or physical scenario differs')
        if row['receipt'] != read(directory/'receipt.json') or row['valid'] != row['receipt']['valid']:
            raise ValueError('paired execution row differs from native receipt')
        path = directory/'result.json'
        if row['result'] != (read(path) if path.exists() else None):
            raise ValueError('paired result differs')
    label, reason = sample(out, case, 'check', point, control, probe, 'body-'+h)
    if label is None:
        return None, reason
    left = read((out/control['result_path']).parent/'actions.json')
    right = read((out/probe['result_path']).parent/'actions.json')
    if left[:point['step']] != right[:point['step']]:
        raise ValueError('exact physical prefix differs before body intervention')
    return {**label, 'body_sha256': h, 'probe_monitor': 'True', 'continuation_policy': 'none',
            'control_success': control['result']['success'], 'probe_success': probe['result']['success'],
            'program_sha256': app['program']['sha256']}, None
