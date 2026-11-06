"""Read-only evidence audit for paired trials; imports no runner or simulator."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

if __package__:
    from .report_astra_suite import tracking_quality
else:
    from report_astra_suite import tracking_quality

INTERFACES = ('cells', 'primitive_tools')
TOKENS = ('input_tokens', 'output_tokens', 'cached_input_tokens', 'reasoning_output_tokens', 'total_tokens')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def read(path, lines=False):
    text = path.read_text(encoding='utf-8')
    return [json.loads(line) for line in text.splitlines() if line.strip()] if lines else json.loads(text)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def usage(record):
    value = record.get('usage') or {}
    prompt, output = value.get('prompt_tokens', 0), value.get('completion_tokens', 0)
    return dict(input_tokens=prompt, output_tokens=output,
                cached_input_tokens=(value.get('prompt_tokens_details') or {}).get('cached_tokens', 0),
                reasoning_output_tokens=(value.get('completion_tokens_details') or {}).get('reasoning_tokens', 0),
                total_tokens=prompt + output)


def transcript_images(message, folder):
    content = message['content']
    if isinstance(content, str):
        return content, []
    need(isinstance(content, list), 'unexpected user message content')
    need(content and content[0].get('type') == 'text', 'user message lacks leading text')
    need(all(part.get('type') == 'image_ref' for part in content[1:]), 'unexpected extra user content')
    hashes = []
    for part in content[1:]:
        name = Path(part['image_ref']).name
        need(name not in ('', '.', '..'), 'invalid image reference')
        hashes.append(sha((folder / 'runtime/images' / name).read_bytes()))
    return content[0]['text'], hashes


def check_transcript(messages, prompt, folder, events, initial_hashes):
    need(messages and messages[0]['role'] == 'user', 'transcript lacks initial user prompt')
    text, images = transcript_images(messages[0], folder)
    need(text == prompt and images == initial_hashes, 'actual initial transcript differs from prompt/card pixels')
    tools = {event['call_id']: event for event in events if event['type'] == 'tool'}
    for index, message in enumerate(messages[1:], 1):
        need(message['role'] in ('assistant', 'tool', 'user'), 'unexpected transcript role')
        if message['role'] != 'user':
            continue
        # With zero nudges, later user messages can only be the native tool-image envelope.
        prior = []
        cursor = index - 1
        while cursor >= 0 and messages[cursor]['role'] == 'tool':
            prior.append(messages[cursor])
            cursor -= 1
        sources, count = [], 0
        for tool in reversed(prior):
            event = tools[tool['tool_call_id']]
            if not event['images']:
                continue
            names = json.loads(tool['content']).get('images') or []
            labels = [names[i] if i < len(names) else f'image_{i}' for i in range(event['images'])]
            labels = [name if name.endswith('.png') else name + '.png' for name in labels]
            sources.append(f"{tool['tool_call_id']} ({', '.join(labels)})")
            count += event['images']
        expected = f"Images returned by tool call {'; '.join(sources)}; they are not part of the text result."
        text, images = transcript_images(message, folder)
        need(count > 0 and text == expected and len(images) == count, 'unexpected or altered extra user input')


def audit_episode(root, cell, manifest):
    folder = root / cell['cell_id']
    row = dict(task=cell['task'], seed=cell['seed'], interface=cell['interface'],
               cell_id=cell['cell_id'], valid=False, success=None, status='pending', errors=[])
    evidence = {}
    def load(relative, lines=False):
        path = folder / relative
        raw = path.read_bytes()
        evidence[relative] = sha(raw)
        return read(path, lines)
    try:
        execution = load('execution.json')
        need(execution['manifest_sha256'] == manifest['identity_sha256'], 'execution manifest mismatch')
        need(execution['cell_id'] == cell['cell_id'], 'execution cell mismatch')
        need(execution['exit_code'] == 0 and execution['timed_out'] is False, 'no clean terminal execution')
        result = load('result.json')
        config = manifest['identity']['config']
        need(all(result[k] == cell[k] for k in ('task', 'seed', 'interface')), 'result cell mismatch')
        need(result['fake'] is config['fake'] and result['model'] == config['model'], 'model/fake mode mismatch')
        need(result['correction_version'] == config['correction_version'], 'prompt correction version mismatch')
        need(type(result['environment_success']) is bool, 'missing boolean environment verdict')
        need(result['status'] in ('completed', 'timeout', 'malformed') and not result['error'], 'invalid policy terminal status')
        protocol = load('runtime/protocol.json')
        accounting = load('runtime/accounting.json')
        generation = load('runtime/generation.json')
        need(protocol == result['protocol'] and accounting == result['accounting'] and generation == result['generation'],
             'episode/runtime records disagree')
        expected = dict(interface=cell['interface'], model=config['model'], budget_s=cell['budget_s'],
                        model_reply_budget=config['model_reply_budget'], interface_call_ceiling=None,
                        feedback=config['feedback'], images=config['images'], max_tokens=config['max_tokens'],
                        reasoning_effort=config['reasoning'], tool_choice='required', nudges=0)
        need(all(protocol.get(k) == v for k, v in expected.items()), 'protocol differs from frozen plan')
        need(generation['status'] == accounting['generation_status'] == result['status'], 'termination records disagree')
        need(accounting['environment_success'] is result['environment_success'], 'environment verdict records disagree')
        need(result['max_episode_steps'] == cell['max_episode_steps'], 'environment horizon differs')
        need(0 <= accounting['env_steps'] <= cell['max_episode_steps'], 'invalid simulator step count')
        if cell['task'] == 'ActiveTrack' and result['environment_success']:
            need(accounting['env_steps'] == 500, 'ActiveTrack pass without full survival horizon')

        responses = load('runtime/responses.jsonl', True)
        events = load('runtime/openai_events.jsonl', True)
        messages = load('runtime/messages.json')
        assistants = [m for m in messages if m['role'] == 'assistant']
        successful = [r for r in responses if r['valid_reply']]
        need(responses == generation['response_models'], 'response journal differs from generation')
        need([r['attempt'] for r in responses] == list(range(1, len(responses) + 1)), 'HTTP attempt sequence differs')
        need(len(responses) == accounting['http_attempts'] == generation['requests'] ==
             len([e for e in events if e['type'] == 'request']), 'HTTP attempt counts disagree')
        need(len(successful) == len(assistants) == accounting['successful_model_replies'] ==
             len([e for e in events if e['type'] == 'assistant']), 'model reply counts disagree')
        need(len(successful) <= config['model_reply_budget'], 'reply budget exceeded')
        models = sorted({r.get('response_model') or '(missing)' for r in successful})
        need(all(r['status_code'] == 200 for r in successful), 'valid reply is not HTTP 200')
        if not config['fake']:
            need(models == [config['model']], 'provider model is missing or differs from requested Astra')
            need(all(isinstance(r.get('usage'), dict) for r in successful), 'missing provider usage report')
        amounts = [usage(r) for r in successful]
        totals = {k: sum(v[k] for v in amounts) for k in TOKENS}
        need(all(type(v[k]) is int and v[k] >= 0 for v in amounts for k in TOKENS), 'invalid token values')
        need(all(accounting[k] == generation[k] == totals[k] for k in TOKENS), 'token totals disagree')
        event_usage = [e['usage'] for e in events if e['type'] == 'assistant']
        for key, source in (('input_tokens', 'prompt'), ('output_tokens', 'completion'),
                            ('cached_input_tokens', 'cached'), ('reasoning_output_tokens', 'reasoning')):
            need(totals[key] == sum(e[source] for e in event_usage), 'event token totals disagree')
        calls = [c for m in assistants for c in m.get('tool_calls', [])]
        names = Counter(c.get('function', {}).get('name') or '' for c in calls)
        need(dict(names) == generation['tool_calls'] and len(calls) == accounting['tool_calls_requested'],
             'requested tool counts disagree')
        need([c['id'] for c in calls] == [m['tool_call_id'] for m in messages if m['role'] == 'tool'] ==
             [e['call_id'] for e in events if e['type'] == 'tool'], 'tool reply/event IDs disagree')
        turns = load('runtime/tool_turns.json')
        ledger = load('runtime/calls.jsonl', True)
        need(ledger == load('calls.jsonl', True), 'primitive ledgers disagree')
        need(len(ledger) == accounting['primitive_calls'], 'primitive count mismatch')
        need(sum(r['stateful'] for r in ledger) == accounting['stateful_primitive_calls'], 'stateful count mismatch')
        need(sum(r.get('env_steps') or 0 for r in ledger) == accounting['env_steps'], 'primitive ledger step sum differs')
        need(sum(t.get('env_steps') or 0 for t in turns) == accounting['env_steps'], 'tool turn step sum differs')
        need(sum(t['tool'] != 'finish' for t in turns) == accounting['interface_calls_executed'], 'interface call count mismatch')
        need(sum(t['tool'] == 'finish' for t in turns) == accounting['finish_calls_executed'], 'finish count mismatch')
        prompt = (folder / 'runtime/prompt.txt').read_bytes()
        need(sha(prompt) == protocol['prompt_sha256'], 'prompt hash mismatch')
        schema = load('runtime/tool_schema.json')
        need(sha(json.dumps(schema, sort_keys=True).encode()) == protocol['tool_schema_sha256'], 'tool schema hash mismatch')
        marker = '# Shared task scoring and termination'
        shared = marker + prompt.decode().split(marker, 1)[1]
        need(sha(shared.encode()) == result['common_context_sha256'] == protocol['common_context_sha256'],
             'shared prompt context hash mismatch')
        pair = {'common_context_sha256': result['common_context_sha256']}
        for name, field in (('scene', 'initial_scene_sha256'), ('observation', 'initial_observation_sha256'),
                            ('trajectory', 'trajectory_sha256')):
            data = load('host_diagnostics/' + name + '.json')
            expected_hash = sha(canonical(data)) if data is not None else None
            need(result[field] == expected_hash, name + ' hash mismatch')
            pair[field] = expected_hash
        if cell['task'] == 'ActiveTrack':
            trajectory = read(folder / 'host_diagnostics/trajectory.json')
            need(trajectory['trajectory_seed'] == result['trajectory_seed'] == cell['trajectory_seed'], 'trajectory seed mismatch')
        images = []
        card = load('card.json')
        ordered_image_hashes = []
        for name, location in card['images'].items():
            images.append({'name': name, 'sha256': sha((folder / 'card' / Path(location).name).read_bytes())})
            ordered_image_hashes.append(images[-1]['sha256'])
        images.sort(key=lambda x: x['name'])
        need(images == result['initial_images'], 'initial image bytes differ')
        check_transcript(messages, prompt.decode(), folder, events, ordered_image_hashes)
        pair['initial_images'] = images
        row.update(valid=True, success=result['environment_success'], status=result['status'],
                   pair_evidence=pair, tokens=totals, actual_models=models,
                   counts={k: accounting[k] for k in ('successful_model_replies', 'http_attempts',
                       'interface_calls_executed', 'primitive_calls', 'stateful_primitive_calls', 'env_steps')})
        if cell['task'] == 'ActiveTrack':
            row['tracking_quality'] = tracking_quality(ledger, accounting['env_steps'])
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        row['status'] = 'incomplete_or_invalid'
        row['errors'].append(str(exc))
    row['evidence_sha256'] = evidence
    return row


def audit(root):
    manifest = read(root / 'manifest.json')
    need(manifest['schema'] == 'pyrua-surrol-paired-suite-v1', 'unsupported manifest')
    need(sha(canonical(manifest['identity'])) == manifest['identity_sha256'], 'manifest hash mismatch')
    plan = manifest['identity']['planned_cells']
    keys = [(c['task'], c['seed'], c['interface']) for c in plan]
    need(plan and len(set(keys)) == len(keys), 'empty or duplicate plan')
    groups = sorted({(c['task'], c['seed']) for c in plan})
    need(set(keys) == {(t, s, i) for t, s in groups for i in INTERFACES}, 'incomplete planned pair')
    need(all(c['cell_id'] == f"{c['task']}_s{c['seed']}_{c['interface']}" for c in plan), 'unexpected cell path')
    config = manifest['identity']['config']
    for cell in plan:
        expected_budget = config['bimanual_budget_s'] if cell['task'] in ('NeedleRegrasp', 'BiPegTransfer') else config['budget_s']
        need(cell['budget_s'] == expected_budget, 'planned task budget contradicts config')
        need(cell['max_episode_steps'] == (500 if cell['task'] == 'ActiveTrack' else 50), 'planned environment horizon differs')
        need(cell['outer_timeout_s'] == expected_budget + config['outer_grace_s'], 'planned outer timeout differs')
    rows = [audit_episode(root, c, manifest) for c in plan]
    lookup = {(r['task'], r['seed'], r['interface']): r for r in rows}
    pairs = []
    for task, seed in groups:
        left, right = [lookup[(task, seed, i)] for i in INTERFACES]
        valid = left['valid'] and right['valid'] and left['pair_evidence'] == right['pair_evidence']
        pairs.append(dict(task=task, seed=seed, verified=valid))
    interfaces = {}
    for interface in INTERFACES:
        selected = [r for r in rows if r['interface'] == interface]
        valid = [r for r in selected if r['valid']]
        interfaces[interface] = dict(planned=len(selected), valid=len(valid),
            successes=sum(r['success'] for r in valid),
            success_fraction_planned=sum(r['success'] for r in valid) / len(selected),
            statuses=dict(Counter(r['status'] for r in selected)),
            tokens={k: sum(r['tokens'][k] for r in valid) for k in TOKENS},
            counts={k: sum(r['counts'][k] for r in valid) for k in ('successful_model_replies', 'http_attempts',
                'interface_calls_executed', 'primitive_calls', 'stateful_primitive_calls', 'env_steps')})
        interfaces[interface]['tasks'] = {
            task: dict(planned=sum(r['task'] == task for r in selected),
                       valid=sum(r['task'] == task for r in valid),
                       successes=sum(r['task'] == task and r['success'] for r in valid))
            for task in sorted({r['task'] for r in selected})}
        interfaces[interface]['goal_tasks'] = dict(
            planned=sum(r['task'] != 'ActiveTrack' for r in selected),
            successes=sum(r['task'] != 'ActiveTrack' and r['success'] for r in valid))
        interfaces[interface]['active_track_survival'] = dict(
            planned=sum(r['task'] == 'ActiveTrack' for r in selected),
            successes=sum(r['task'] == 'ActiveTrack' and r['success'] for r in valid))
        interfaces[interface]['active_track_quality'] = [dict(seed=r['seed'], **r['tracking_quality'])
            for r in valid if r['task'] == 'ActiveTrack']
    return dict(schema='paired-independent-audit-v1', manifest_sha256=manifest['identity_sha256'],
                fake=manifest['identity']['config']['fake'], planned_episodes=len(plan),
                valid_episodes=sum(r['valid'] for r in rows), verified_pairs=sum(p['verified'] for p in pairs),
                complete_valid=all(r['valid'] for r in rows) and all(p['verified'] for p in pairs),
                interfaces=interfaces, pairs=pairs, episodes=rows,
                notes=['Success is the frozen backend verdict, including success reached before a later runtime timeout.',
                       'Missing/invalid episodes remain in the planned denominator. Reported token sums cover valid episodes only.',
                       'Goal tasks and ActiveTrack survival must be interpreted separately.',
                       'This direct-tools control is not an end-to-end reproduction of RPent.'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--allow-partial', action='store_true')
    args = parser.parse_args()
    root, out = args.suite.resolve(), args.out.resolve()
    if out == root or root in out.parents:
        parser.error('report must be outside the read-only source suite')
    report = audit(root)
    if not report['complete_valid'] and not args.allow_partial:
        parser.error('refusing final report: evidence is incomplete or inconsistent')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('fake','planned_episodes','valid_episodes','verified_pairs','complete_valid','interfaces')}))


if __name__ == '__main__':
    main()
