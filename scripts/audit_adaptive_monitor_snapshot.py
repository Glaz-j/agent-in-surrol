"""Read-only audit of settled native/model attempts in an ongoing factorial.

This checks actual execution, runtime decisions and resource accounting. It is
not a final audit of branch fitting, acquisition choices or held-out selection.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.run_adaptive_monitor_factorial import implementation
from scripts.report_monitor_factorial import replay, need
from repro.program_learning.artifacts import read, write_new, sha, digest, verify_seal, validate_program
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import _strict_json, _usage
from repro.monitor_learning.learning import runtime_valid
from repro.monitor_evolution.transport import ONLINE_TOOL
from repro.monitor_evolution.checkpoints import online_cell
from repro.adaptive_monitor.proposal import TOOL, validate_population
from repro.adaptive_monitor.scenarios import specification
from repro.efficiency.scenarios import transformed_action


def audit(out):
    m = verify_seal(read(out/'manifest.json'))
    need(m['implementation'] == implementation(), 'implementation drift')
    for p, h in m['inputs'].items(): need(sha(out/p) == h, 'frozen input drift')
    for p, h in m['external_inputs'].items(): need(sha(ROOT/p) == h, 'historical input drift')
    # Claims and settlements are immutable. A claim absent from this snapshot
    # may appear later; it is never treated as a settled attempt here.
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    entries = {e['claim']['sha256']: e for e in budget['attempts'] if e['receipt'] is not None}
    jobs = {read(p)['claim']['sha256']: p for p in out.rglob('*-job.json')}
    proposals = {read(p)['sha256']: p.parent for p in out.rglob('claim.json')}
    programs = set()
    episodes = []
    models = []
    for h, e in entries.items():
        claim, settlement = e['claim'], e['receipt']
        if claim['kind'] == 'model_call':
            need(h in proposals, 'model claim has no request')
            pd = proposals[h]
            r = read(pd/'result.json')
            raw = (pd/'request.body.json').read_bytes()
            body = _strict_json(raw.decode('utf-8'))
            tool = body['tools'][0]
            need(tool in (TOOL, ONLINE_TOOL) and raw == request_bytes(body['messages'], tool), 'model request contract differs')
            need(claim['proposal_sha256'] == r['request_sha256'] == sha(pd/'request.body.json'), 'model request hash differs')
            need(r['tool_sha256'] == digest(tool) and r['generator_sha256'] == sha(ROOT/'repro/program_learning/proposals.py'), 'model implementation differs')
            need(settlement['evidence_sha256'] == sha(pd/'result.json'), 'model settlement differs')
            payload = tokens = None
            if (pd/'response.body').exists():
                need(sha(pd/'response.body') == r['response_sha256'], 'response drift')
                try:
                    payload = _strict_json((pd/'response.body').read_text(encoding='utf-8'))
                    tokens = _usage(payload)
                except (ValueError, TypeError): pass
            need(tokens == r['tokens'] and r['automatic_retries'] == 0 and r['http_attempts'] == 1, 'usage/retries differ')
            need(settlement['costs'] == {'tokens': tokens['total_tokens'] if tokens else None,
                 'wall_s': r['wall_s'], 'http_attempts': r['http_attempts']}, 'model paid cost differs')
            need(settlement['status'] == ('completed' if r['status'] == 'valid_proposal' else r['status']), 'model disposition differs')
            if r['status'] == 'valid_proposal':
                need(r['http_status'] == 200 and payload['model'] == 'gpt-6-astra' and tokens is not None, 'accepted model routing differs')
                need(payload.get('usage') == r['provider_usage'] and payload['model'] == r['response_model'], 'model metadata differs')
                choices = payload['choices']
                need(len(choices) == 1 and choices[0]['finish_reason'] == 'tool_calls', 'ambiguous completion')
                message = choices[0]['message']
                need(message['role'] == 'assistant' and len(message['tool_calls']) == 1, 'tool completion differs')
                call = message['tool_calls'][0]
                need(call['type'] == 'function' and call['function']['name'] == tool['function']['name'], 'wrong proposal tool')
                value = _strict_json(call['function']['arguments'])
                if tool == TOOL: validate_population(value)
                else:
                    program = read(pd.parents[2]/'program.json')
                    online_cell(program, value['repair_body'])
                need(value == read(pd/'submission.json') and r['submission_sha256'] == sha(pd/'submission.json'), 'submission differs')
            else: need(not (pd/'submission.json').exists(), 'rejected proposal retained')
            models.append({'path': pd.relative_to(out).as_posix(), 'status': r['status'], 'tokens': tokens, 'wall_s': r['wall_s']})
            continue
        need(h in jobs, 'physical claim has no job')
        jp = jobs[h]
        job = read(jp)
        dest = ROOT/job['out']
        need(dest.is_relative_to(out), 'foreign episode path')
        program = verify_seal(job['program'])
        need(job['case']['id'] == dest.relative_to(out).as_posix(), 'episode identifier differs')
        spec = specification(job['scenario_parameters'], program['task'], program['max_episode_steps'])
        need(job['case']['condition'] == spec['condition'], 'scenario identity differs')
        need(job['implementation'] == m['implementation'] and job['manifest_sha256'] == m['sha256'], 'job protocol differs')
        need(job['budget_path'] == (out/'budget').relative_to(ROOT).as_posix()
             and job['budget_limits'] == m['limits'] and job['budget_owner'] == m['budget_owner'], 'budget ownership differs')
        need(claim['proposal_sha256'] == digest({'program': program['sha256'], 'case': job['case'],
             'policy': job['policy'], 'scenario_sha256': digest(spec)}), 'physical claim inputs differ')
        if program['sha256'] not in programs:
            validate_program(program)
            programs.add(program['sha256'])
        process = read(dest/'process.json')
        r = read(dest/'result.json') if (dest/'result.json').exists() else None
        valid = runtime_valid(dest, r, process)
        rec = {'job_sha256': sha(jp), 'process_sha256': sha(dest/'process.json'),
               'result_sha256': sha(dest/'result.json') if r else None, 'valid': valid,
               'model_result_hashes': {p.relative_to(dest).as_posix(): sha(p) for p in sorted((dest/'allocation/models').glob('*/result.json'))}}
        need(read(dest/'receipt.json') == rec and settlement['evidence_sha256'] == sha(dest/'receipt.json'), 'native receipt differs')
        costs = {'env_steps': r.get('env_steps') if r else None,
                 'public_state_queries': r.get('public_state_queries') if r else None,
                 'episode_wall_s_including_model_wait': r.get('total_wall_s') if r else None}
        need(settlement['costs'] == costs, 'native cost differs')
        need(settlement['status'] == (('completed' if r['success'] else 'task_failure') if valid else 'runtime_error'), 'native disposition differs')
        if r:
            for p, value in r['evidence_sha256'].items(): need(sha(dest/p) == value, 'native evidence drift')
            need(read(dest/'program.json') == program and r['program_sha256'] == program['sha256'], 'native program differs')
            need(read(dest/'scenario.json') == spec and r['scenario_sha256'] == digest(spec), 'native scenario differs')
            need(r['implementation_sha256'] == digest(m['implementation']), 'native implementation differs')
            if 'env_steps' in r:
                actions = read(dest/'actions.json')
                need(r['env_steps'] == len(actions) <= program['max_episode_steps'], 'native horizon/action count differs')
                need([v['step'] for v in actions] == list(range(len(actions))), 'native action clock differs')
                for action in actions:
                    need(np.array_equal(transformed_action(action['requested'], action['step'], spec), action['applied']), 'applied physical perturbation differs')
                need(r['public_state_queries'] == sum(x['name'] == 'view_env_state' for x in read(dest/'public_trace.json')), 'native query count differs')
            if valid and job['policy'] is not None:
                replay(dest, job)
                allocation = read(dest/'allocation-summary.json')
                need(r['model_calls'] == allocation['model_calls'] and r['model_tokens'] == allocation['known_model_tokens'], 'runtime model accounting differs')
            elif valid:
                assistants = [v for v in read(dest/'native_runtime/messages.json') if v.get('role') == 'assistant']
                need(assistants == program['responses'], 'recorded native source dispatch differs')
                need(r['model_calls'] == r['model_tokens'] == 0, 'unexpected original-code model call')
        episodes.append({'path': dest.relative_to(out).as_posix(), 'valid': valid, 'success': bool(valid and r['success']),
                         'steps': costs['env_steps'], 'queries': costs['public_state_queries']})
    need(len(episodes)+len(models) == len(entries), 'unaccounted settled attempt')
    return {'schema': 'adaptive-monitor-execution-snapshot-v1', 'snapshot_verified': True,
            'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__), 'native_replay_auditor_sha256': sha(ROOT/'scripts/report_monitor_factorial.py'),
            'claims_at_start': len(budget['attempts']), 'pending_at_start': budget['unsettled'],
            'physical_attempts_verified': len(episodes), 'invalid_executions': sum(not e['valid'] for e in episodes),
            'model_attempts_verified': len(models), 'known_tokens': sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
            'unknown_token_attempts': sum(r['tokens'] is None for r in models),
            'episode_rows': episodes, 'model_results': models,
            'scope': 'settled execution, runtime replay and cost audit only; full learning/selection/acquisition audit still required'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    try: result = audit(args.root.resolve())
    except Exception as exc:
        result = {'snapshot_verified': False, 'error_type': type(exc).__name__, 'message': str(exc), 'auditor_sha256': sha(__file__)}
    write_new(args.out, result)
    print(json.dumps({k: v for k, v in result.items() if k not in ('episode_rows', 'model_results')}))
    return 0 if result['snapshot_verified'] else 2


if __name__ == '__main__': raise SystemExit(main())
