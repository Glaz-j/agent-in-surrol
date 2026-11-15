"""Common frozen design, point selection, libraries and native choice audit."""
import copy
import json
import math

from repro.program_learning.artifacts import read, digest
from repro.adaptive_monitor.scenarios import MIXED, STRONG, specification
from repro.recovery_continuation.evidence import events
from repro.recovery_joint.compiler import application as simple_application
from scripts.run_monitor_factorial import points, priority
from .compiler import application, entries_checked
from .model import packed, features, pl_policy_choose

TRAIN_SEEDS = (2002, 2003)
GATE_SEEDS = (2012, 2013)
MODES = {'nn': ('none', 'none'), 'ns': ('none', 'simple'), 'sn': ('simple', 'none'), 'ss': ('simple', 'simple')}
BODY_IDS = ('fixed_simple', 'fixed_historical', 'matched_0', 'matched_1', 'unfed_0', 'unfed_1')
LIBRARIES = {'fixed': ('fixed_simple', 'fixed_historical'),
             'matched': ('fixed_simple', 'fixed_historical', 'matched_0', 'matched_1'),
             'unfed': ('fixed_simple', 'fixed_historical', 'unfed_0', 'unfed_1')}
ARMS = ('original', 'simple', *[mode+'_'+library for mode in MODES for library in LIBRARIES])


def cases(parents):
    if set(parents) != {0, 1, 2}:
        raise ValueError('the three frozen training source programs are required')
    result = []
    for pid, parent in sorted(parents.items()):
        for phase, split, seeds, conditions in (
                ('train', 'development', TRAIN_SEEDS, [('mixed', MIXED)]),
                ('gate', 'gate', GATE_SEEDS, [('strong', STRONG), ('mixed', MIXED)])):
            for seed in seeds:
                for name, parameters in conditions:
                    spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                    result.append({'id': f'{phase}-p{pid}-s{seed}-{name}', 'split': split, 'phase': phase,
                                   'program': pid, 'seed': seed, 'condition': spec['condition'], 'condition_group': name,
                                   'parameters': copy.deepcopy(parameters), 'cluster': f'p{pid}-s{seed}'})
    return result


def point_plan(out, selected_cases, references, cap):
    """Choose states by discrepancy and index coverage, never by final outcome."""
    if set(references) != {c['id'] for c in selected_cases} or type(cap) is not int or cap < 1:
        raise ValueError('reference coverage or checkpoint cap differs')
    result = []
    for case in selected_cases:
        row = references[case['id']]
        trace = events(out, row)
        available = []
        seen = set()
        for point in points(out, row):
            if point['index'] in seen:
                raise ValueError('duplicate native point')
            seen.add(point['index'])
            used = sum(e['repair_invoked'] for e in trace if e['checkpoint'] < point['index'])
            if point['allowed'] and point['remaining'] > 0 and used < 2:
                available.append({'point': point, 'repair_invocations_before': used})
        chosen = []
        if available:
            chosen.append(min(available, key=lambda p: (priority(p['point']), p['point']['index'])))
            while len(chosen) < min(cap, len(available)):
                rest = [p for p in available if p not in chosen]
                chosen.append(min(rest, key=lambda p: (-min(abs(p['point']['index']-q['point']['index']) for q in chosen),
                                                       priority(p['point']), p['point']['index'])))
        result.append({'case': case['id'], 'reference_valid': row['valid'], 'available_points': len(available),
                       'selected': sorted(chosen, key=lambda p: p['point']['index'])})
    return result


def groups(selected_cases, plan):
    by_case = {c['id']: c for c in selected_cases}
    grouped = {}
    for row in plan:
        for selected in row['selected']:
            grouped.setdefault(selected['point']['index'], []).append(by_case[row['case']])
    return {index: sorted(items, key=lambda c: c['id']) for index, items in sorted(grouped.items())}


def libraries(objects, records):
    bodies = {b['id']: b for b in objects['bodies']}
    result = {'original': {'kind': 'original'}, 'simple': {'kind': 'simple'}}
    for mode in MODES:
        if set(records[mode]) != set(BODY_IDS):
            raise ValueError('complete training dispositions required')
        for library, ids in LIBRARIES.items():
            arm = mode+'_'+library
            missing = [name for name in ids if records[mode][name]['status'] != 'fitted']
            if missing:
                result[arm] = {'kind': 'simple', 'disposition': 'incomplete_training_fallback', 'missing': missing}
            else:
                result[arm] = {'kind': 'portfolio', 'disposition': 'learned', 'entries': [
                    {'id': name, 'body': bodies[name]['body'], 'model': records[mode][name]['model']} for name in ids]}
    return result


def gate_applications(out, selected_cases, objects, spec, ref, arm):
    result = {}
    for pid in sorted({c['program'] for c in selected_cases}):
        parent = read(out/'parents'/f'{pid}.json')
        if spec['kind'] == 'original':
            result[pid] = {'kind': 'original', 'program': parent}
        elif spec['kind'] == 'simple':
            result[pid] = simple_application(parent, objects['base'], ref, candidate_id='pr_'+arm,
                body=objects['base']['pair']['repair_body'], fixed_monitor=objects['base']['pair']['monitor_expression'])
        elif spec['kind'] == 'portfolio':
            result[pid] = application(parent, objects['base'], ref, spec['entries'], candidate_id='pr_'+arm)
        else:
            raise ValueError('unknown library disposition')
    return result


def body_events(out, rows, spec, base):
    if spec['kind'] == 'original':
        return []
    ordered = entries_checked(spec['entries'], base) if spec['kind'] == 'portfolio' else None
    models = [packed(e['model']) for e in ordered] if ordered else None
    baseline_index = next(i for i, e in enumerate(ordered) if e['id'] == 'fixed_simple') if ordered else None
    result = []
    for cid, row in rows.items():
        if not row['valid']:
            continue
        point, choice, used = None, None, 0
        for message in read((out/row['result_path']).parent/'native_runtime/messages.json'):
            if message.get('role') != 'tool':
                continue
            for line in json.loads(message['content']).get('stdout', '').splitlines():
                if line.startswith('EVOLUTION_CHECKPOINT '):
                    if choice is not None:
                        raise ValueError('unconsumed choice log')
                    point = json.loads(line.split(' ', 1)[1])
                elif line.startswith('POLICY_RELATIVE_CHOICE '):
                    if not ordered or choice is not None or point is None or not point['allowed']:
                        raise ValueError('unexpected policy-choice event')
                    choice = json.loads(line.split(' ', 1)[1])
                elif line.startswith('EVOLUTION_INTERVENTION '):
                    event = json.loads(line.split(' ', 1)[1])
                    if point is None or not point['allowed'] or event['action'] != 'check':
                        raise ValueError('intervention lacks fresh checkpoint')
                    if ordered:
                        if choice is None or choice['repair_invocations_before'] != used:
                            raise ValueError('selection lacks native repair-count provenance')
                        x = choice['features']
                        if x:
                            expected = features(point['features'], used)
                            if len(x) != 9 or any(not math.isclose(a, b, rel_tol=0., abs_tol=1e-12) for a, b in zip(x, expected)):
                                raise ValueError('deployed features differ from paired-training features')
                            selected = pl_policy_choose(models, x, baseline_index, choice['baseline_active'])
                        else:
                            selected = -1
                        if selected != choice['selected_index']:
                            raise ValueError('native selection differs from reconstructed model')
                        chosen = ordered[selected]['id'] if selected >= 0 else None
                        matches = event['fired'] == (selected >= 0) and event['repair_invoked'] == (selected >= 0)
                    else:
                        chosen = 'fixed_simple' if event['repair_invoked'] else None
                        matches = event['fired'] == (not bool(point['features'][0]))
                    result.append({'case': cid, 'checkpoint': point['index'], 'chosen': chosen, 'steps': event['steps'],
                                   'matches': matches, 'fired': event['fired'], 'repair_invoked': event['repair_invoked'],
                                   'repair_invocations_before': used})
                    used += int(event['repair_invoked'])
                    if used > 2:
                        raise ValueError('native recovery count exceeded')
                    point, choice = None, None
        if choice is not None:
            raise ValueError('incomplete native selection event')
    return result


def training_sample(mode, label):
    return {**label, 'id': mode+'/'+label['id'], 'split': 'development', 'phase': 'train'} if label is not None else None


def training_record(mode, body, plan, references, probes, samples, model):
    expected = sum(len(p['selected']) for p in plan)
    complete = (all(r['valid'] for r in references.values()) and bool(samples)
                and len(samples) == len(probes) == expected
                and all(p['control']['valid'] and p['probe']['valid'] for p in probes))
    if (model is not None) != complete:
        raise ValueError('model disposition differs from complete evidence')
    return {'status': 'fitted' if complete else 'incomplete_training', 'mode': mode, 'body_sha256': body,
            'model': model, 'reference_count': len(references), 'planned_pairs': sum(len(p['selected']) for p in plan),
            'retained_samples': len(samples), 'excluded_samples': len(probes)-len(samples),
            'samples_sha256': digest(samples), 'positive_samples': sum(s['value'] > 0 for s in samples),
            'scope': 'Controls shared across bodies; references shared across suffixes. '
                     'Those executions remain charged in the study ledger, not repeated per model.'}
