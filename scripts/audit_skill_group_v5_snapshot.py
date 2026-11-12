"""Read-only paid execution/model snapshot; full learning-chain audit is separate."""
import argparse
import json
import re
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.run_skill_group_factorial_v5 import implementation, BASE_STRUCTURE
from repro.skill_factorial_reachable.search import request_contract, ATOMIC
from scripts.report_monitor_factorial import need
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json, _usage
from repro.monitor_learning.learning import runtime_valid
from repro.skill_group_reachable.proposal import validate_population, validate_candidate_prefix, validate_required_structure
from repro.skill_group_learning_v3.evidence import group_events
from repro.adaptive_monitor.scenarios import specification
from repro.efficiency.scenarios import transformed_action


def expected_contract(relative_path, view, manifest):
    match = re.fullmatch(r'search/(A|joint|atomic|fixed)/round([0-9]+)/proposal', relative_path)
    need(match is not None, 'unexpected factorial proposal location')
    branch, round_index = match[1], int(match[2])
    need(relative_path == f'search/{branch}/round{round_index}/proposal', 'noncanonical proposal location')
    need(round_index < manifest['rounds'], 'undeclared factorial round')
    need(view['branch'] == branch and view['round'] == round_index, 'request identity differs')
    structure = ATOMIC if branch == 'atomic' else BASE_STRUCTURE if branch == 'fixed' else None
    need(view['required_structure'] == structure, 'required control structure differs')
    namespace, system, tool = request_contract(branch, round_index, structure)
    return namespace, structure, system, tool


def audit(out):
    m = verify_seal(read(out/'manifest.json'))
    need(m['schema'] == 'skill-group-factorial-v5', 'wrong corrective factorial schema')
    need(m['implementation'] == implementation(), 'implementation drift')
    for path, expected in m['inputs'].items(): need(sha(out/path) == expected, 'frozen input drift')
    for path, expected in m['external_inputs'].items(): need(sha(ROOT/path) == expected, 'historical input drift')
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    settled = {e['claim']['sha256']: e for e in budget['attempts'] if e['receipt'] is not None}
    job_paths = list(out.rglob('*-job.json'))
    jobs = {read(p)['claim']['sha256']: p for p in job_paths}
    claim_paths = list(out.rglob('claim.json'))
    proposals = {read(p)['sha256']: p.parent for p in claim_paths}
    need(len(jobs) == len(job_paths) and len(proposals) == len(claim_paths), 'duplicate paid job/proposal')
    parents = {i: read(out/'parents'/f'{i}.json') for i in sorted({c['program'] for c in m['cases'] if c['split'] == 'development'})}
    programs, episodes, models = set(), [], []
    for key, entry in settled.items():
        claim, settlement = entry['claim'], entry['receipt']
        if claim['kind'] == 'model_call':
            need(key in proposals, 'paid model request missing')
            path = proposals[key]
            r = read(path/'result.json')
            raw = (path/'request.body.json').read_bytes()
            body = _strict_json(raw.decode('utf-8'))
            view = read(path.parent/'view.json')
            namespace, structure, system, tool = expected_contract(path.relative_to(out).as_posix(), view, m)
            need(raw == (path.parent/'request.planned.json').read_bytes(), 'planned model request differs')
            need(raw == request_bytes([{'role': 'system', 'content': system},
                {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], tool), 'model input contract differs')
            need(claim['proposal_sha256'] == r['request_sha256'] == sha(path/'request.body.json'), 'model request hash differs')
            need(r['tool_sha256'] == digest(tool) and r['generator_sha256'] == sha(ROOT/'repro/program_learning/proposals.py'), 'model generator differs')
            need(settlement['evidence_sha256'] == sha(path/'result.json'), 'model settlement differs')
            payload = tokens = None
            if (path/'response.body').exists():
                need(sha(path/'response.body') == r['response_sha256'], 'model response drift')
                try:
                    payload = _strict_json((path/'response.body').read_text(encoding='utf-8'))
                    tokens = _usage(payload)
                except (ValueError, TypeError): pass
            need(tokens == r['tokens'] and r['automatic_retries'] == 0 and r['http_attempts'] == 1, 'model usage/retries differ')
            need(settlement['costs'] == {'tokens': tokens['total_tokens'] if tokens else None,
                'wall_s': r['wall_s'], 'http_attempts': r['http_attempts']}, 'model costs differ')
            need(settlement['status'] == ('completed' if r['status'] == 'valid_proposal' else r['status']), 'model disposition differs')
            if r['status'] == 'valid_proposal':
                need(r['http_status'] == 200 and payload['model'] == r['response_model'] == 'gpt-6-astra' and tokens is not None, 'model routing metadata differs')
                need(payload['usage'] == r['provider_usage'], 'raw model usage differs')
                choices = payload['choices']
                need(len(choices) == 1 and choices[0]['finish_reason'] == 'tool_calls', 'ambiguous completion')
                message = choices[0]['message']
                need(message['role'] == 'assistant' and len(message['tool_calls']) == 1, 'completion role/calls differ')
                call = message['tool_calls'][0]
                need(call['type'] == 'function' and call['function']['name'] == tool['function']['name'], 'proposal function differs')
                value = _strict_json(call['function']['arguments'])
                known = {v['id']: v for v in view['retained_versions']}
                need(len(known) == len(view['retained_versions']), 'duplicate known version')
                validate_required_structure(value, structure)
                validate_candidate_prefix(value, namespace)
                validate_population(value, parents, known_candidates=view['known_candidate_ids'], known_versions=known)
                if view['required_structure'] is not None:
                    need(all(c['structure'] == view['required_structure'] for c in value['candidates']), 'fixed structure changed')
                need(value == read(path/'submission.json') and sha(path/'submission.json') == r['submission_sha256'], 'accepted submission differs')
            else: need(not (path/'submission.json').exists(), 'rejected model submission retained')
            models.append({'path': path.relative_to(out).as_posix(), 'status': r['status'], 'tokens': tokens, 'wall_s': r['wall_s']})
            continue
        need(key in jobs, 'paid physical job missing')
        jp = jobs[key]
        job = read(jp)
        dest = (ROOT/job['out']).resolve()
        need(dest.is_relative_to(out), 'foreign physical execution')
        program = verify_seal(job['program'])
        need(job['policy'] is None, 'unexpected online execution policy')
        need(job['case']['id'] == dest.relative_to(out).as_posix(), 'physical execution identity differs')
        spec = specification(job['scenario_parameters'], program['task'], program['max_episode_steps'])
        need(job['case']['condition'] == spec['condition'], 'scenario identity differs')
        need(job['implementation'] == m['implementation'] and job['manifest_sha256'] == m['sha256'], 'physical protocol differs')
        need(job['budget_path'] == (out/'budget').relative_to(ROOT).as_posix() and
            job['budget_limits'] == m['limits'] and job['budget_owner'] == m['budget_owner'], 'physical budget differs')
        need(claim['proposal_sha256'] == digest({'program': program['sha256'], 'case': job['case'],
            'policy': None, 'scenario_sha256': digest(spec)}), 'physical claim differs')
        if program['sha256'] not in programs:
            validate_program(program)
            programs.add(program['sha256'])
        process = read(dest/'process.json')
        r = read(dest/'result.json') if (dest/'result.json').exists() else None
        valid = runtime_valid(dest, r, process)
        need(not list((dest/'allocation').rglob('*')), 'unexpected online model artifacts')
        receipt = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
            'result_sha256': sha(dest/'result.json') if r else None, 'valid': valid, 'model_result_hashes': {}}
        need(read(dest/'receipt.json') == receipt and settlement['evidence_sha256'] == sha(dest/'receipt.json'), 'physical receipt differs')
        costs = {'env_steps': r.get('env_steps') if r else None, 'public_state_queries': r.get('public_state_queries') if r else None,
                 'episode_wall_s_including_model_wait': r.get('total_wall_s') if r else None}
        need(settlement['costs'] == costs, 'physical costs differ')
        need(settlement['status'] == (('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'), 'physical disposition differs')
        ev = None
        if r:
            for name, expected in r['evidence_sha256'].items(): need(sha(dest/name) == expected, 'native evidence drift')
            need(read(dest/'program.json') == program and r['program_sha256'] == program['sha256'], 'native program differs')
            need(read(dest/'scenario.json') == spec and r['scenario_sha256'] == digest(spec), 'native scenario differs')
            need(r['implementation_sha256'] == digest(m['implementation']), 'native implementation differs')
            if 'env_steps' in r:
                actions = read(dest/'actions.json')
                need(r['env_steps'] == len(actions) <= program['max_episode_steps'], 'native horizon differs')
                need([a['step'] for a in actions] == list(range(len(actions))), 'physical action clock differs')
                for action in actions:
                    need(np.array_equal(transformed_action(action['requested'], action['step'], spec), action['applied']), 'physical perturbation differs')
                need(r['public_state_queries'] == sum(a['name'] == 'view_env_state' for a in read(dest/'public_trace.json')), 'query count differs')
            if valid:
                assistants = [v for v in read(dest/'native_runtime/messages.json') if v.get('role') == 'assistant']
                need(assistants == program['responses'], 'native source dispatch differs')
                need(r['model_calls'] == r['model_tokens'] == 0, 'unexpected native model call')
                ev = group_events(out, {'valid': valid, 'result_path': (dest/'result.json').relative_to(out).as_posix()})
        episodes.append({'path': dest.relative_to(out).as_posix(), 'valid': valid, 'success': bool(valid and r['success']),
            'steps': costs['env_steps'], 'queries': costs['public_state_queries'],
            'group_entries': len(ev['entry']) if ev else None,
            'body_attempts': sum(d['applied'] for d in ev['dispatch']) if ev else None,
            'body_returns': len(ev['return']) if ev else None})
    need(len(episodes)+len(models) == len(settled), 'unaccounted settled claim')
    return {'schema': 'skill-group-execution-snapshot-v5', 'snapshot_verified': True,
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'claims_at_start': len(budget['attempts']), 'pending_at_start': budget['unsettled'],
        'physical_attempts_verified': len(episodes), 'invalid_executions': sum(not e['valid'] for e in episodes),
        'model_attempts_verified': len(models), 'known_tokens': sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
        'unknown_token_attempts': sum(r['tokens'] is None for r in models), 'episode_rows': episodes, 'model_results': models,
        'scope': 'settled physical/model execution and cost evidence only; full search, fitting, calibration and held-out isolation reconstruction still required'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'snapshot_verified': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('episode_rows', 'model_results')}), flush=True)
    return 0 if result['snapshot_verified'] else 2


if __name__ == '__main__': raise SystemExit(main())
