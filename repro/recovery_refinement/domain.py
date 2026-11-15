"""Frozen case construction and common library controls for revised bodies."""
import copy
import json

from repro.adaptive_monitor.scenarios import CLEAN, STRONG, MIXED, NOVEL, ECM, specification
from repro.program_learning.artifacts import read
from repro.recovery_joint import anchored
from repro.recovery_joint.compiler import application
from scripts.run_monitor_factorial import FIXED

TRAIN_SEEDS = tuple(range(1802, 1812))
GATE_SEEDS = (1812, 1813)
CALIBRATION_SEEDS = (1820, 1821, 1822)
SCREEN_SEEDS = tuple(range(1840, 1850))
ARMS = ('original', 'simple', 'fixed_library', 'initial_library', 'matched_library', 'no_new_feedback_library')
ORIGINS = {'fixed_library': ('fixed',), 'initial_library': ('fixed', 'initial'),
           'matched_library': ('fixed', 'matched'), 'no_new_feedback_library': ('fixed', 'no_new_feedback')}


def cases(parents):
    if set(parents) != set(range(13)):
        raise ValueError('all thirteen frozen source programs required')
    result = []
    for pid, parent in sorted(parents.items()):
        if pid < 3:
            parts = [('development', 'prefix', TRAIN_SEEDS[:2], [('mixed', MIXED)]),
                     ('development', 'extension', TRAIN_SEEDS[2:], [('mixed', MIXED)]),
                     ('gate', 'gate', GATE_SEEDS, [('strong', STRONG), ('mixed', MIXED)]),
                     ('calibration', 'calibration', CALIBRATION_SEEDS, [('clean', CLEAN), ('strong', STRONG)])]
        else:
            conditions = [('clean', CLEAN)] if parent['task'] in ECM else [('clean', CLEAN), ('strong', STRONG), ('additional', NOVEL)]
            parts = [('screening', 'screening', SCREEN_SEEDS, conditions)]
        for split, phase, seeds, conditions in parts:
            for seed in seeds:
                for name, parameters in conditions:
                    spec = specification(parameters, parent['task'], parent['max_episode_steps'])
                    result.append({'id': f'{split}-p{pid}-s{seed}-{name}', 'split': split, 'phase': phase,
                                   'program': pid, 'seed': seed, 'condition': spec['condition'],
                                   'condition_group': name, 'parameters': copy.deepcopy(parameters),
                                   'cluster': f'p{pid}-s{seed}'})
    if len({c['id'] for c in result}) != len(result):
        raise ValueError('duplicate native case')
    return result


def limits():
    # Native compiler allows <=16 cells and reserves one for local intervention:
    # at most 14 source checkpoints plus one unmonitored control per scene/body.
    prefix = 8*6*15 + 12*len(ARMS)
    extension = 8*24*15 + (18+220)*len(ARMS)
    return {'prefix': prefix, 'extension': extension, 'full': prefix+extension}


def libraries(objects, records, samples):
    """All arms use the same supported selector, with disclosed fit fallbacks."""
    body_map = {b['id']: b for b in objects['bodies']}
    if len(body_map) != len(objects['bodies']) or set(records) != set(body_map) or set(samples) != set(body_map):
        raise ValueError('complete candidate training dispositions required')
    result = {'original': {'kind': 'original'}, 'simple': {'kind': 'simple'}}
    for arm, origins in ORIGINS.items():
        selected = [b for b in objects['bodies'] if b['origin'] in origins]
        names = {b['id'] for b in selected}
        if not {'fixed_simple', 'fixed_historical'} <= names or len(selected) > 4:
            raise ValueError('same fixed library and at most two additional bodies required')
        missing = [b['id'] for b in selected if records[b['id']]['status'] != 'fitted']
        if missing:
            result[arm] = {'kind': 'simple', 'disposition': 'incomplete_training_fallback', 'missing': missing}
            continue
        entries = []
        for b in selected:
            model = records[b['id']]['model']
            entries.append({'id': b['id'], 'body': b['body'], 'model': model,
                            'support': anchored.build_support(model, samples[b['id']])})
        result[arm] = {'kind': 'portfolio', 'entries': entries,
                       'disposition': 'learned_library', 'body_ids': [b['id'] for b in selected]}
    return result


def applications(out, selected_cases, objects, spec, ref, arm):
    result = {}
    for pid in sorted({c['program'] for c in selected_cases}):
        parent = read(out/'parents'/f'{pid}.json')
        if spec['kind'] == 'original' or parent['task'] in ECM:
            result[pid] = {'kind': 'original' if spec['kind'] == 'original' else 'ecm_original_fallback', 'program': parent}
        elif spec['kind'] == 'simple':
            result[pid] = application(parent, objects['base'], ref,
                body=objects['base']['pair']['repair_body'], candidate_id='refined_'+arm,
                fixed_monitor=objects['base']['pair']['monitor_expression'])
        elif spec['kind'] == 'portfolio':
            result[pid] = anchored.compile_portfolio(parent, objects['base'], ref, spec['entries'],
                baseline_id='fixed_simple', candidate_id='refined_'+arm)
        else:
            raise ValueError('unknown recovery library specification')
    return result


def body_events(out, rows, spec):
    """Infer exact compiled dispatcher choice and check native fired/step events.

    Full execution and application reconstruction are the caller's audit duty.
    This is explicitly inferred body identity, not an instrumented body-ID log.
    """
    events = []
    if spec['kind'] == 'original':
        return events
    for cid, row in rows.items():
        if not row['valid']:
            continue
        point = None
        for message in read((out/row['result_path']).parent/'native_runtime/messages.json'):
            if message.get('role') != 'tool':
                continue
            for line in json.loads(message['content']).get('stdout', '').splitlines():
                if line.startswith('EVOLUTION_CHECKPOINT '):
                    point = json.loads(line.split(' ', 1)[1])
                elif line.startswith('EVOLUTION_INTERVENTION '):
                    event = json.loads(line.split(' ', 1)[1])
                    if point is None or not point['allowed']:
                        raise ValueError('body event lacks eligible checkpoint')
                    active = not bool(point['features'][0])
                    chosen = ('fixed_simple' if active else None) if spec['kind'] == 'simple' else anchored.choose(
                        spec['entries'], point['features'], baseline_id='fixed_simple', baseline_active=active)
                    matches = event['fired'] == (chosen is not None)
                    events.append({'case': cid, 'checkpoint': point['index'], 'chosen': chosen,
                                   'steps': event['steps'], 'matches': matches, 'fired': event['fired'],
                                   'attribution': 'inferred from reconstructed compiled dispatcher'})
    return events
