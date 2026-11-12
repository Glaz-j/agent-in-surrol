"""Task-prefix-only proposals and empirical regression-gated library updates."""
import copy
import json

from repro.program_learning.artifacts import read, write_new, sha, digest
from repro.program_learning.analysis import python_cells
from repro.program_learning.proposals import request_bytes, propose
from .proposal import validate_population, proposal_contract, validate_required_structure, validate_candidate_prefix
from .engine import matrix, acquire
from repro.skill_group_learning_v3.evidence import public_feedback, structure_metrics, select_candidate
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_factorial import pair_check

FIXED_STRUCTURE = {'cut_expression': '0', 'max_statements': 4, 'interface_mode': 'sequence'}
BRANCHES = ('joint', 'fixed', 'single')
ORDERS = (((3, 4), (5, 6), (7, 8)), ((5, 6), (7, 8), (3, 4)), ((7, 8), (3, 4), (5, 6)))
ORIGINAL = {'candidate': None, 'policy': None, 'ref': None}


def prefix(order, stage):
    if type(stage) is not int or not 0 <= stage < len(order): raise ValueError('invalid arrival stage')
    return tuple(i for batch in order[:stage+1] for i in batch)


def validate_update(value, parents, current, branch, registry, *, candidate_prefix=None):
    if branch not in BRANCHES: raise ValueError('unknown continual branch')
    validate_required_structure(value, FIXED_STRUCTURE if branch == 'fixed' else None)
    validate_candidate_prefix(value, candidate_prefix)
    candidate = current['candidate']
    known = {v['id']: v for v in candidate['versions']} if candidate else {}
    validate_population(value, parents, known_candidates=(candidate['id'],) if candidate else (), known_versions=known)
    for proposed in value['candidates']:
        if proposed['id'] in registry['candidate_ids']: raise ValueError('historical candidate id reused')
        if any(v['id'] in registry['version_ids'] and v['id'] not in known for v in proposed['versions']):
            raise ValueError('retired version id reused; create a new explicit revision')
        if branch != 'single' and known and not set(known) & {v['id'] for v in proposed['versions']}:
            raise ValueError('retained-version update discarded every previous active version')
    return value


def make_view(out, m, cases, current_rows, current, *, order_index, new_programs, branch, stage, rejected, registry, chars):
    allowed = {c['id']: c for c in m['cases'] if c['split'] == 'development'}
    if not cases or any(allowed.get(c['id']) != c for c in cases): raise ValueError('unregistered development prefix')
    if set(current_rows) != {c['id'] for c in cases}: raise ValueError('current evidence coverage differs')
    seen = sorted({c['program'] for c in cases})
    order = m['orders'][order_index]
    expected = set(prefix(order, stage))
    if set(seen) != expected or set(new_programs) != set(order[stage]): raise ValueError('task prefix differs from frozen arrival order')
    if {c['id'] for c in cases} != {key for key, c in allowed.items() if c['program'] in expected}:
        raise ValueError('incomplete development prefix')
    sources = []
    for i in seen:
        parent = read(out/'parents'/f'{i}.json')
        sources.append({'newly_arrived': i in new_programs, 'cells': [c['code'] for c in python_cells(parent['responses'])]})
    feedback = {}
    for label, selected, limit in (('new', [c for c in cases if c['program'] in new_programs], 2),
                                   ('old', [c for c in cases if c['program'] not in new_programs], 1)):
        feedback[label] = public_feedback(out, selected, {c['id']: current_rows[c['id']] for c in selected}, limit=limit, chars=chars) if selected else []
        for item in feedback[label]: item.pop('executed_source', None)
    candidate = current['candidate']
    return {'branch': branch, 'stage': stage, 'api_reference': read(out/'api-reference.json'), 'source_programs': sources,
        'current_candidate': candidate, 'current_policy': current['policy'], 'current_execution_evidence': feedback,
        'previous_rejection': rejected, 'required_structure': FIXED_STRUCTURE if branch == 'fixed' else None,
        'reserved_candidate_ids': registry['candidate_ids'], 'reserved_version_ids': registry['version_ids'],
        'runtime_contract': 'Versions intercept public action methods only; ordinary state queries remain native and are never dispatched as version calls. Historical IDs cannot be repurposed; exact current active versions may be retained.',
        'objective': 'Improve newly arrived programs and runtime cost while preserving earlier-task competence. Use only this observed task prefix.',
        'update_rule': ('Only one version survives deployment; propose alternative versions and the best fixed one will replace the previous version after validation.'
                        if branch == 'single' else 'Keep at least one exact previous active version in every proposal when a current library exists; at most four active versions may coexist. Boundaries may change and competence is remeasured.'),
        'feedback_limits': {'new_examples': 2, 'old_examples': 1, 'characters_per_output': chars},
        'scope': 'development-only task prefix; future task code, calibration outcomes and evaluation results are absent'}


def generate(out, m, cases, current_rows, current, *, order_index, new_programs, branch, stage, label, rejected, registry, ledger, api_key):
    namespace = 'o'+str(order_index)+'_'+branch+'_s'+str(stage)+'_'
    system, tool = proposal_contract(FIXED_STRUCTURE if branch == 'fixed' else None, candidate_prefix=namespace)
    for chars in (2400, 1200, 600):
        view = make_view(out, m, cases, current_rows, current, order_index=order_index, new_programs=new_programs,
                         branch=branch, stage=stage, rejected=rejected, registry=registry, chars=chars)
        raw = request_bytes([{'role': 'system', 'content': system},
                             {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], tool)
        if len(raw) <= 128000: break
    if len(raw) > 128000: raise ValueError('continual proposal exceeds bounded request')
    base = out/'search'/label
    write_new(base/'view.json', view)
    with (base/'request.planned.json').open('xb') as f: f.write(raw)
    parents = {i: read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in cases})}
    validator = lambda value: validate_update(value, parents, current, branch, registry, candidate_prefix=namespace)
    result = propose(raw, tool, base/'proposal', ledger, validator, api_key=api_key, timeout_s=m['proposal_timeout_s'])
    rejection = None
    if result['status'] != 'valid_proposal':
        rejection = {'status': result['status'], 'error_type': result['error_type'], 'stage': result['error_stage']}
        if result['error_stage'] == 'submission_validation':
            try:
                response = read(base/'proposal/response.body')
                value = json.loads(response['choices'][0]['message']['tool_calls'][0]['function']['arguments'])
                validator(value)
            except (ValueError, TypeError, KeyError, IndexError, SyntaxError) as exc:
                rejection['validation_feedback'] = str(exc)[:400]
        write_new(base/'rejection.json', rejection)
        return [], None, rejection
    path = base/'proposal/submission.json'
    ref = {'study_manifest_sha256': m['sha256'], 'path': path.relative_to(out).as_posix(), 'sha256': sha(path)}
    return read(path)['candidates'], ref, None


def deployment(record, branch):
    if branch != 'single':
        return {'candidate': record['candidate'], 'ref': record['ref'],
                'policy': {'kind': 'learned', 'models': record['model']['models'], 'threshold': 0.}}
    version = record['best_fixed_version']
    if version is None: raise ValueError('no valid single version')
    candidate = copy.deepcopy(record['candidate'])
    parent_id = candidate['id']
    candidate.update(id='single_'+digest(candidate)[:16], parents=[parent_id],
                     versions=[v for v in candidate['versions'] if v['id'] == version],
                     rationale='Deterministic single-active-version projection of '+parent_id)
    return {'candidate': candidate, 'policy': {'kind': 'fixed', 'version': version},
            'ref': {'kind': 'single_active_version_projection', 'source': record['ref'], 'source_candidate': parent_id}}


def choose_update(candidates, incumbent, reference, incumbent_apps, branch):
    rows = {'incumbent': incumbent}
    metrics = {'incumbent': structure_metrics(incumbent_apps, [])}
    costs = {'incumbent': 0.}
    for key, record in candidates.items():
        if record['status'] != 'valid_candidate': continue
        value = record['fixed'].get(record['best_fixed_version']) if branch == 'single' else record['learned']
        if value is not None:
            rows[key], metrics[key], costs[key] = value, record['metrics'], record['validation_resource_units']
    # The incumbent has no additional acquisition cost; its actually rerun
    # development matrix still remains fully charged in the study ledger.
    return select_candidate(rows, reference, metrics, costs)


def acceptance(incumbent, proposed, old_ids):
    if set(incumbent) != set(proposed) or not set(old_ids) <= set(incumbent): raise ValueError('calibration case coverage differs')
    for key in incumbent:
        if incumbent[key]['valid'] and proposed[key]['valid']:
            pair_check(incumbent[key]['result'], proposed[key]['result'])
    before, after = fitness(incumbent, incumbent), fitness(proposed, incumbent)
    old_regressions = sum(bool(incumbent[key]['valid'] and incumbent[key]['result']['success'] and
        not (proposed[key]['valid'] and proposed[key]['result']['success'])) for key in old_ids)
    improved = after['successes'] > before['successes'] or (after['successes'] == before['successes'] and after['utility'] > before['utility'])
    accepted = before['eligible'] and after['eligible'] and old_regressions == 0 and improved
    return {'accepted': accepted, 'incumbent': before, 'proposed': after, 'old_case_count': len(old_ids),
        'old_regressions': old_regressions, 'new_regressions': after['regressions']-old_regressions,
        'scope': 'fresh paired scene screen preserving observed old-task successes and improving total completion or runtime utility; no population guarantee'}


def update(out, m, cases, calibration_cases, original, current, *, order_index, new_programs, branch, stage, label, rejected, registry, ledger, api_key):
    if current['candidate'] is None:
        incumbent = {c['id']: original[c['id']] for c in cases}
        incumbent_apps = {}
        write_new(out/'stages'/label/'incumbent-reference.json', {'matrix': 'matrices/development/original.json', 'cases': [c['id'] for c in cases]})
    else:
        incumbent, incumbent_apps = matrix(out, m, cases, 'development/'+label+'/incumbent', current['candidate'], current['policy'], ledger, current['ref'])
    reference = {c['id']: original[c['id']] for c in cases}
    values, ref, rejection = generate(out, m, cases, incumbent, current, order_index=order_index, new_programs=new_programs, branch=branch,
                                    stage=stage, label=label, rejected=rejected, registry=registry, ledger=ledger, api_key=api_key)
    registry = {'candidate_ids': sorted(set(registry['candidate_ids']) | {c['id'] for c in values}),
                'version_ids': sorted(set(registry['version_ids']) | {v['id'] for c in values for v in c['versions']})}
    records = {}
    for index, value in enumerate(values):
        key = 'candidate'+str(index)
        records[key] = acquire(out, m, cases, label+'/'+key, value, ledger, ref, reference, fit=branch != 'single')
    decision = choose_update(records, incumbent, reference, incumbent_apps, branch)
    write_new(out/'stages'/label/'development-selection.json', decision)
    selected = decision['selected']
    if selected in (None, 'incumbent'):
        result = {'plan': current, 'development_selection': selected, 'accepted': False, 'reason': 'no eligible improved development candidate'}
    else:
        proposal = deployment(records[selected], branch)
        before, _ = matrix(out, m, calibration_cases, 'calibration/'+label+'/incumbent', current['candidate'], current['policy'], ledger, current['ref'])
        after, _ = matrix(out, m, calibration_cases, 'calibration/'+label+'/proposed', proposal['candidate'], proposal['policy'], ledger, proposal['ref'])
        gate = acceptance(before, after, [c['id'] for c in calibration_cases if c['program'] not in new_programs])
        write_new(out/'stages'/label/'calibration.json', gate)
        result = {'plan': proposal if gate['accepted'] else current, 'development_selection': selected,
                  'accepted': gate['accepted'], 'proposed_plan': proposal, 'calibration': gate}
    if result['plan']['candidate'] is not None:
        registry['candidate_ids'] = sorted(set(registry['candidate_ids']) | {result['plan']['candidate']['id']})
    write_new(out/'stages'/label/'checkpoint.json', {'result': result, 'registry': registry, 'budget': ledger.summary()})
    return result['plan'], rejection, registry
