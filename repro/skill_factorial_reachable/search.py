"""Native structure/version search with separate A and joint feedback paths."""
import json

from repro.program_learning.artifacts import read, write_new, sha
from repro.program_learning.proposals import request_bytes, propose
from repro.skill_groups.routing import fit_router
from repro.monitor_factorial.learning import fitness
from repro.skill_group_reachable.proposal import validate_population, proposal_contract, validate_required_structure, validate_candidate_prefix
from repro.skill_group_reachable.engine import acquire, matrix
from repro.skill_group_learning_v3.evidence import public_feedback, select_candidate


ATOMIC = {'cut_expression': '0', 'max_statements': 1, 'interface_mode': 'sequence'}


def catalog(records):
    versions = {}
    for record in records.values():
        for version in record['candidate']['versions']:
            previous = versions.setdefault(version['id'], version)
            if previous != version: raise ValueError('retained version identity changed')
    return versions


def rows_for(record, *, joint):
    if record.get('status') != 'valid_candidate': return None
    if joint: return record['learned']
    version = record['best_fixed_version']
    return record['fixed'].get(version)


def feedback_view(out, cases, records, original, *, branch, round_index, fixed_structure, examples, chars):
    joint = branch != 'A'
    available = {key: r for key, r in records.items() if rows_for(r, joint=joint) is not None}
    scores = {key: fitness(rows_for(r, joint=joint), original) for key, r in available.items()}
    selected = sorted(available, key=lambda key: (-scores[key]['successes'], scores[key]['regressions'],
                                                -scores[key]['utility'], key))[:2]
    views = []
    for key in selected:
        record = available[key]
        item = {'candidate': record['candidate'], 'fixed_scores': record['fixed_scores'],
                'metrics': record['metrics'], 'validation_resource_units': record['validation_resource_units'],
                'execution_evidence': public_feedback(out, cases, rows_for(record, joint=joint), limit=examples, chars=chars)}
        # The model already receives original code and all version bodies. The
        # emitted runtime is an implementation detail, not more failure evidence.
        for evidence in item['execution_evidence']: evidence.pop('executed_source', None)
        if joint:
            samples = read(out/record['samples_path'])
            item.update(competence_model=record['model'], learned_score=record['learned_score'],
                group_interventions=[{field: sample[field] for field in
                    ('version', 'features', 'value', 'reference_success', 'candidate_success', 'body_attempts')}
                    for sample in sorted(samples, key=lambda sample: (sample['value'], sample['id']))[:6]])
        views.append(item)
    original_feedback = public_feedback(out, cases, original, limit=examples, chars=chars)
    for evidence in original_feedback: evidence.pop('executed_source', None)
    return {'branch': branch, 'round': round_index, 'training': read(out/'training-context.json'),
            'original_execution_evidence': original_feedback, 'candidate_feedback': views,
            'known_candidate_ids': sorted(records), 'retained_versions': list(catalog(records).values()),
            'required_structure': fixed_structure,
            'constraint': 'Both proposals must use required_structure exactly when it is non-null; optimize their executable versions under that structure.',
            'feedback_limits': {'candidates': 2, 'examples': examples, 'characters_per_output': chars},
            'scope': 'development-only feedback; A never receives learned routing outcomes or competence coefficients'}


def request_contract(branch, round_index, structure):
    if branch not in ('A', 'joint', 'atomic', 'fixed') or type(round_index) is not int or round_index < 0:
        raise ValueError('invalid factorial request identity')
    namespace = branch.lower()+'_r'+str(round_index)+'_'
    system, tool = proposal_contract(structure, candidate_prefix=namespace)
    return namespace, system, tool


def generate(out, m, cases, original, records, *, branch, round_index, fixed_structure, ledger, api_key):
    parents = {i: read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in cases})}
    namespace, system, tool = request_contract(branch, round_index, fixed_structure)
    for examples, chars in ((3, 2400), (2, 1200), (1, 600)):
        view = feedback_view(out, cases, records, original, branch=branch, round_index=round_index,
                             fixed_structure=fixed_structure, examples=examples, chars=chars)
        raw = request_bytes([{'role': 'system', 'content': system},
                             {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], tool)
        if len(raw) <= 128000: break
    if len(raw) > 128000: raise ValueError('bounded group proposal exceeds request cap')
    base = out/'search'/branch/f'round{round_index}'
    write_new(base/'view.json', view)
    with (base/'request.planned.json').open('xb') as f: f.write(raw)
    known_versions = catalog(records)
    def validate(value):
        validate_required_structure(value, fixed_structure)
        validate_candidate_prefix(value, namespace)
        validate_population(value, parents, known_candidates=tuple(records), known_versions=known_versions)
        return value
    result = propose(raw, tool, base/'proposal', ledger, validate, api_key=api_key, timeout_s=m['proposal_timeout_s'])
    if result['status'] != 'valid_proposal': return [], None
    submission = base/'proposal/submission.json'
    # Runtime source provenance is relative to this immutable study, not an
    # absolute workstation path. Both body and submission hashes remain stored.
    ref = {'study_manifest_sha256': m['sha256'], 'path': submission.relative_to(out).as_posix(), 'sha256': sha(submission)}
    return read(submission)['candidates'], ref


def select(out, branch, records, original):
    joint = branch != 'A'
    rows = {'original': original}
    metrics = {'original': {'paired_improved_control_episodes': 0, 'interfaces_shared_across_programs': 0,
                            'probed_source_action_calls': 0, 'compressed_native_source_bytes': 0}}
    costs = {'original': 0}
    for key, record in records.items():
        candidate_rows = rows_for(record, joint=joint)
        if candidate_rows is not None:
            rows[key], metrics[key], costs[key] = candidate_rows, record['metrics'], record['validation_resource_units']
    decision = select_candidate(rows, original, metrics, costs)
    write_new(out/'search'/branch/'selection.json', decision)
    if decision['selected'] is None: raise RuntimeError('no valid original or group candidate')
    return None if decision['selected'] == 'original' else records[decision['selected']]


def search_branch(out, m, cases, original, seed, *, branch, fixed_structure, ledger, api_key):
    if branch not in ('A', 'joint', 'atomic', 'fixed'): raise ValueError('unknown factorial search branch')
    # A receives the shared fixed candidate, but never its learned scores. Fixed
    # controls must not borrow seed outcomes measured under a different boundary.
    records = {seed['candidate']['id']: seed} if fixed_structure is None or seed['candidate']['structure'] == fixed_structure else {}
    for round_index in range(m['rounds']):
        candidates, ref = generate(out, m, cases, original, records, branch=branch, round_index=round_index,
                                  fixed_structure=fixed_structure, ledger=ledger, api_key=api_key)
        for candidate in candidates:
            records[candidate['id']] = acquire(out, m, cases, branch+'/'+candidate['id'], candidate, ledger, ref,
                                                original, fit=branch != 'A')
    return select(out, branch, records, original)


def fixed_plan(record):
    if record is None: return {'candidate': None, 'policy': None, 'ref': None}
    version = record['best_fixed_version']
    if version is None: raise ValueError('no valid fixed version')
    return {'candidate': record['candidate'], 'policy': {'kind': 'fixed', 'version': version}, 'ref': record['ref']}


def calibrate_plan(out, m, cases, original, record, *, name, ledger, refit=False):
    if record is None:
        decision = {'selected': 'original', 'reason': 'development selected original'}
        write_new(out/'calibration'/name/'selection.json', decision)
        return fixed_plan(None)
    model = fit_router(read(out/record['samples_path'])) if refit else record['model']
    if model is None: raise ValueError('missing competence model')
    write_new(out/'calibration'/name/'model.json', {'model': model, 'refit_after_A_selection': refit,
        'source_samples_sha256': sha(out/record['samples_path'])})
    plans = {'original': fixed_plan(None), 'fixed': fixed_plan(record)}
    for threshold in m['thresholds']:
        plans[str(threshold)] = {'candidate': record['candidate'], 'ref': record['ref'],
                                'policy': {'kind': 'learned', 'models': model['models'], 'threshold': threshold}}
    rows = {'original': original}
    for key, plan in plans.items():
        if key != 'original':
            rows[key], _ = matrix(out, m, cases, f'calibration/{name}/{key}', plan['candidate'], plan['policy'], ledger, plan['ref'])
    scores = {key: fitness(value, original) for key, value in rows.items()}
    # A paired no-regression screen is empirical calibration only. It also
    # includes the unmodified program, so unknown/failed costs cannot win.
    reference_valid = scores['original']['eligible']
    eligible = [key for key, score in scores.items() if reference_valid and score['eligible'] and score['regressions'] == 0]
    selected = min(eligible, key=lambda key: (-scores[key]['successes'], -scores[key]['utility'], key)) if eligible else 'original'
    decision = {'selected': selected, 'scores': scores, 'plan': plans[selected], 'reference_valid': reference_valid,
                'scope': 'independent scene calibration; no claim of population or physical safety guarantee'}
    write_new(out/'calibration'/name/'selection.json', decision)
    return plans[selected]
