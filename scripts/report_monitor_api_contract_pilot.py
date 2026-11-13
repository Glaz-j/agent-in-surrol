"""Reconstruct the bounded API-documentation probe and every paid attempt.

Execution checks derive from the frozen adaptive-monitor snapshot auditor.
This version reconstructs the isolated transport, exact prompt treatment,
public checkpoint selection and paired prefixes; it makes no new model calls.
"""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scripts.run_monitor_api_contract_pilot import implementation
from scripts.report_monitor_factorial import need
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


def execution_audit(out):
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
            need(tool == ONLINE_TOOL and raw == request_bytes(body['messages'], tool), 'model request contract differs')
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
    return {'schema': 'monitor-api-contract-execution-snapshot-v1', 'snapshot_verified': True,
            'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__), 'native_replay_auditor_sha256': sha(__file__),
            'claims_at_start': len(budget['attempts']), 'pending_at_start': budget['unsettled'],
            'physical_attempts_verified': len(episodes), 'invalid_executions': sum(not e['valid'] for e in episodes),
            'model_attempts_verified': len(models), 'known_tokens': sum(r['tokens']['total_tokens'] for r in models if r['tokens']),
            'unknown_token_attempts': sum(r['tokens'] is None for r in models),
            'episode_rows': episodes, 'model_results': models,
            'scope': 'settled execution, runtime replay and cost evidence; paired checkpoint/prompt reconstruction is supplied by the enclosing pilot audit'}


import copy
import hashlib
import shutil
import tempfile
from unittest.mock import patch
from repro.monitor_api_contract.transport import ContractFactorialTransport, online_system
from repro.monitor_continuation.transport import canonical_request
from scripts.run_monitor_api_contract_pilot import ARMS, NONE, selected_policy, verify_inputs
from scripts.run_monitor_factorial import points, select_points, pair_check
from repro.adaptive_monitor.proposal import compile_candidate
from repro.adaptive_monitor.scenarios import STRONG, MIXED
from repro.monitor_factorial.learning import fitness
from scripts.run_monitor_api_contract_pilot import SEEDS

def replay(dest,job):
    transcript=read(dest/'native_runtime/messages.json');dirs=sorted((dest/'allocation/models').glob('*/result.json'))
    model_index=0
    with tempfile.TemporaryDirectory(prefix='factorial-audit-') as directory:
        transport=ContractFactorialTransport(job['program'],job['policy'],Path(directory)/'allocation',None,
            model_timeout_s=job['model_timeout_s'],contract_mode=job['contract_mode'])
        def archived(raw,tool,target,ledger,validator,**kwargs):
            nonlocal model_index
            need(model_index<len(dirs),'runtime replay requests unrecorded model')
            pd=dirs[model_index].parent;model_index+=1;r=read(pd/'result.json')
            need(raw==(pd/'request.body.json').read_bytes() and tool==ONLINE_TOOL,'runtime request context differs')
            if r['status']=='valid_proposal':
                payload=_strict_json((pd/'response.body').read_text())
                value=validator(_strict_json(payload['choices'][0]['message']['tool_calls'][0]['function']['arguments']))
                need(value==read(pd/'submission.json'),'online submission differs')
                need(read(pd/'executable.json')=={'code':online_cell(job['program'],value['repair_body']),
                    'submission_sha256':sha(pd/'submission.json')},'online executable differs')
            target=Path(target);target.mkdir(parents=True)
            for name in ('submission.json','result.json'):
                if (pd/name).exists():shutil.copyfile(pd/name,target/name)
            return r
        with patch('repro.monitor_evolution.transport.propose',side_effect=archived):
            for i,message in enumerate(transcript):
                if message.get('role')!='assistant':continue
                _,response=transport('',{'messages':transcript[:i]},job['model_timeout_s'])
                need(response['choices'][0]['message']==message,'native continuation differs')
        need(model_index==len(dirs),'recorded model not reached in replay')
        need(transport.summary()==read(dest/'allocation-summary.json'),'allocation summary differs')
        for folder in ('decisions','support'):
            actual={p.name:read(p) for p in (dest/'allocation'/folder).glob('*.json')}
            reproduced={p.name:read(p) for p in (transport.out/folder).glob('*.json')}
            need(actual==reproduced,'allocation '+folder+' differs')
        need((dest/'allocation/dispatch.jsonl').read_bytes()==transport.journal.read_bytes(),'dispatch journal differs')
        need(read(dest/'allocation/api-contract.json')==read(transport.out/'api-contract.json'),'API documentation record differs')


def repair_errors(dest):
    """Distinguish a valid native episode from an exception in generated repair."""
    path = dest/'native_runtime/messages.json'
    if not path.exists(): return {'evidence_available': False, 'errors': []}
    calls, errors = set(), []
    for message in read(path):
        if message.get('role') == 'assistant':
            for call in message.get('tool_calls', []):
                function = call['function']
                if function['name'] == 'python' and json.loads(function['arguments']).get('code', '').startswith('def ev_model_repair():'):
                    calls.add(call['id'])
        if message.get('role') != 'tool' or message.get('tool_call_id') not in calls: continue
        payload = json.loads(message['content'])
        text = str(payload.get('exception') or payload.get('error') or '')
        if text:
            errors.append({'call_id': message['tool_call_id'],
                           'category': 'step_clip_bound' if 'step_clip must be in' in text else 'other_runtime_exception',
                           'tool_payload_sha256': digest(payload)})
    return {'evidence_available': True, 'errors': errors}


def audit(out):
    m = verify_inputs(out)
    terminal = read(out/'results.json')
    need(terminal['status'] == 'finished', 'pilot is not terminal')
    expected_cases = [{'id': f'p{pid}-s{seed}-{condition}', 'program': pid, 'seed': seed,
                       'condition_group': condition, 'parameters': parameters}
                      for pid in range(3) for seed in SEEDS
                      for condition, parameters in (('strong', STRONG), ('mixed', MIXED))]
    need(m['cases'] == expected_cases and m['arms'] == list(ARMS), 'case/arm protocol differs')
    need(m['limits'] == {'rollout': 36, 'model_call': 24}, 'budget caps differ')
    for pid in range(3):
        app = compile_candidate(read(out/'parents'/f'{pid}.json'), read(out/'candidate.json'), m['candidate_ref'])
        need(app == read(out/'applications'/f'{pid}.json'), 'compiled program differs')
        validate_program(app['program'], verify_native=True)
    need(read(ROOT/m['candidate_ref']['path'])['candidate'] == read(out/'candidate.json'), 'historical candidate differs')
    execution = execution_audit(out)
    budget = BudgetLedger(out/'budget', m['limits'], owner=m['budget_owner']).summary()
    need(budget == terminal['budget'] and budget['unsettled'] == 0, 'terminal budget differs')
    need(budget['consumed']['rollout'] == 36 and budget['consumed']['model_call'] <= 24, 'attempt schedule exceeds caps')
    matrices = {arm: read(out/'matrices'/f'{arm}.json') for arm in ('control', *ARMS)}
    case_ids = {c['id'] for c in m['cases']}
    need(all(set(rows) == case_ids for rows in matrices.values()), 'matrix coverage differs')
    selected = {}
    for case in m['cases']:
        chosen = select_points(points(out, matrices['control'][case['id']]), 1)
        selected[case['id']] = chosen[0] if chosen else None
    need(selected == read(out/'checkpoint-selection.json'), 'public checkpoint selection differs')
    seen, models_seen, details, pair_records = set(), set(), [], []
    for label, rows in matrices.items():
        mode = 'abbreviated' if label == 'control' else label
        for index, case in enumerate(m['cases']):
            point = selected[case['id']]
            relative = ('control' if label == 'control' else 'evaluation/'+label)+'/'+case['id']
            dest = out/relative
            jp = dest.parent/(dest.name+'-job.json')
            job = read(jp)
            policy = NONE if label == 'control' else selected_policy(point)
            program = read(out/'applications'/f"{case['program']}.json")['program']
            spec = specification(case['parameters'], program['task'], program['max_episode_steps'])
            physical_case = {'id': relative, 'seed': case['seed'], 'condition': spec['condition']}
            expected_job = {'program': program, 'case': physical_case, 'policy': policy,
                            'scenario_parameters': case['parameters'], 'contract_mode': mode,
                            'implementation': m['implementation'], 'manifest_sha256': m['sha256'], 'claim': job['claim'],
                            'out': dest.relative_to(ROOT).as_posix(), 'budget_path': (out/'budget').relative_to(ROOT).as_posix(),
                            'budget_limits': m['limits'], 'budget_owner': m['budget_owner'], 'model_timeout_s': m['model_timeout_s']}
            need(job == expected_job, 'job differs: '+relative)
            if label == 'control':
                need(job['claim']['slot'] < 12, 'control was not in the first paid batch')
            else:
                order = ARMS if index % 2 == 0 else ARMS[::-1]
                need(job['claim']['slot'] == 12+2*index+order.index(label), 'treatment order differs')
            actual = read(dest/'result.json') if (dest/'result.json').exists() else None
            receipt = read(dest/'receipt.json')
            paths = sorted((dest/'allocation/models').glob('*/result.json'))
            models = [read(p) for p in paths]
            wall = sum(v['wall_s'] for v in models) if actual and len(models) == actual['model_calls'] else None
            row = {'result': actual, 'valid': receipt['valid'], 'receipt': receipt, 'model_wall_s': wall,
                   'result_path': (dest/'result.json').relative_to(out).as_posix()}
            need(row == rows[case['id']], 'matrix row differs')
            need(relative not in seen, 'repeated episode')
            seen.add(relative)
            need(len(models) <= int(label != 'control' and point is not None), 'unexpected model request')
            for path in paths:
                key = path.parent.relative_to(out).as_posix()
                need(key not in models_seen, 'reused online model attempt')
                models_seen.add(key)
                request = read(path.parent/'request.body.json')
                need(request['messages'][0] == {'role': 'system', 'content': online_system(mode)}, 'online API treatment differs')
            if actual:
                need(actual['schema'] == 'monitor-api-contract-episode-v1' and actual['contract_mode'] == mode, 'worker treatment differs')
            errors = repair_errors(dest)
            details.append({'arm': label, 'case': case['id'], 'valid': row['valid'],
                            'success': bool(row['valid'] and actual and actual['success']),
                            'steps': actual.get('env_steps') if actual else None,
                            'queries': actual.get('public_state_queries') if actual else None,
                            'model_attempts': len(models), 'model_statuses': [x['status'] for x in models],
                            'known_tokens': sum(x['tokens']['total_tokens'] for x in models if x['tokens']),
                            'unknown_token_attempts': sum(x['tokens'] is None for x in models),
                            'repair_errors': errors, 'point_eligible': point is not None})
    need(seen == {x['path'] for x in execution['episode_rows']}, 'unaccounted native attempt')
    need(models_seen == {x['path'] for x in execution['model_results']}, 'unaccounted model attempt')
    for case in m['cases']:
        cid, point = case['id'], selected[case['id']]
        control = matrices['control'][cid]
        requests = {}
        matched = {}
        for arm in ARMS:
            row = matrices[arm][cid]
            dest = out/'evaluation'/arm/cid
            if control['valid'] and row['valid']:
                pair_check(control['result'], row['result'])
                if point is not None:
                    actual_points = [p for p in points(out, row) if p['index'] == point['index']]
                    need(actual_points == [point], 'paired public checkpoint differs')
                    decision = read(dest/'allocation/decisions'/f"{point['index']:03d}.json")
                    need(decision['action'] == 'model', 'paired probe action differs')
                    left = read(out/'control'/cid/'actions.json')[:point['step']]
                    right = read(dest/'actions.json')[:point['step']]
                    need(left == right, 'paid physical prefix differs')
                matched[arm] = True
            else: matched[arm] = False
            files = list((dest/'allocation/models').glob('*/request.body.json'))
            if files:
                need(len(files) == 1, 'multiple probe requests')
                requests[arm] = canonical_request(files[0].read_bytes())
        request_match = None
        if set(requests) == set(ARMS):
            left, right = (copy.deepcopy(requests[arm]) for arm in ARMS)
            left['messages'][0]['content'] = right['messages'][0]['content']
            need(left == right, 'paired model context differs beyond system text/native elapsed time')
            request_match = True
        pair_records.append({'case': cid, 'eligible_point': point is not None,
                             'physical_prefix_verified': matched, 'both_requests_context_matched': request_match})
    summary = {}
    for arm in ('control', *ARMS):
        entries = [x for x in details if x['arm'] == arm]
        summary[arm] = {'fitness': fitness(matrices[arm], matrices['control']),
                        'eligible_checkpoint_cases': sum(x['point_eligible'] for x in entries),
                        'model_attempts': sum(x['model_attempts'] for x in entries),
                        'known_tokens': sum(x['known_tokens'] for x in entries),
                        'unknown_token_attempts': sum(x['unknown_token_attempts'] for x in entries),
                        'repair_exception_episodes': sum(bool(x['repair_errors']['errors']) for x in entries),
                        'step_bound_exception_episodes': sum(any(e['category'] == 'step_clip_bound' for e in x['repair_errors']['errors']) for x in entries),
                        'missing_repair_evidence_episodes': sum(not x['repair_errors']['evidence_available'] for x in entries)}
    return {'schema': 'monitor-api-contract-pilot-audit-v1', 'audit_valid': True,
            'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
            'execution_snapshot': execution, 'terminal_budget': budget,
            'summary': summary, 'episodes': details, 'paired_contexts': pair_records,
            'scope': m['scope']+' Failed and invalid attempts remain in totals. Native episode validity is reported separately from generated-repair exceptions. This does not evaluate a recalibrated learned allocator or establish a single-sentence causal effect.'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    result = audit(args.root.resolve())
    write_new(args.out, result)
    print(json.dumps({'audit_valid': result['audit_valid'], 'summary': result['summary'],
                      'native_attempts': result['execution_snapshot']['physical_attempts_verified'],
                      'model_attempts': result['execution_snapshot']['model_attempts_verified']}))


if __name__ == '__main__': main()
