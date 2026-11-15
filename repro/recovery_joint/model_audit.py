"""Audit the separate paid body-generation ledger without altering old studies."""
from pathlib import Path

from repro.program_learning.artifacts import read, sha, digest
from repro.program_learning.budget import BudgetLedger
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import MODEL, _strict_json, _usage
from .proposal import TOOL, validate_population


def audit(out, *, limits, owner):
    """Verify every settled call, including rejected/failed requests.

    The enclosing study separately verifies frozen prompts, chronological
    feedback, unique proposal identifiers, native runs and final selection.
    """
    out = Path(out)
    budget = BudgetLedger(out/'proposal-budget', limits, owner=owner).summary()
    locations = {}
    for path in out.rglob('claim.json'):
        claim = read(path)
        if claim['owner'] != owner:
            continue
        if claim['sha256'] in locations:
            raise ValueError('duplicate proposal claim location')
        locations[claim['sha256']] = path.parent
    calls = []
    for entry in budget['attempts']:
        claim, settlement = entry['claim'], entry['receipt']
        if claim['kind'] != 'model_call':
            raise ValueError('physical attempt charged to generation ledger')
        if settlement is None:
            continue
        directory = locations.get(claim['sha256'])
        if directory is None or read(directory/'claim.json') != claim:
            raise ValueError('settled proposal has no matching request claim')
        r = read(directory/'result.json')
        raw = (directory/'request.body.json').read_bytes()
        payload = _strict_json(raw.decode('utf-8'))
        if payload['tools'] != [TOOL] or raw != request_bytes(payload['messages'], TOOL):
            raise ValueError('body generation request contract differs')
        if not (claim['proposal_sha256'] == r['request_sha256'] == sha(directory/'request.body.json')):
            raise ValueError('proposal request binding differs')
        source = Path(__file__).resolve().parents[1]/'program_learning/proposals.py'
        if r['tool_sha256'] != digest(TOOL) or r['generator_sha256'] != sha(source):
            raise ValueError('proposal implementation differs')
        if settlement['evidence_sha256'] != sha(directory/'result.json'):
            raise ValueError('proposal settlement evidence differs')
        response = tokens = None
        if (directory/'response.body').exists():
            if sha(directory/'response.body') != r['response_sha256']:
                raise ValueError('proposal response drift')
            try:
                response = _strict_json((directory/'response.body').read_text(encoding='utf-8'))
                tokens = _usage(response)
            except (ValueError, TypeError):
                pass
        if tokens != r['tokens'] or r['automatic_retries'] != 0 or r['http_attempts'] != 1:
            raise ValueError('proposal usage/retry accounting differs')
        expected_cost = {'tokens': tokens['total_tokens'] if tokens else None,
                         'wall_s': r['wall_s'], 'http_attempts': 1}
        if settlement['costs'] != expected_cost:
            raise ValueError('proposal paid cost differs')
        status = 'completed' if r['status'] == 'valid_proposal' else r['status']
        if settlement['status'] != status:
            raise ValueError('proposal settlement status differs')
        if r['status'] == 'valid_proposal':
            if (r['http_status'] != 200 or tokens is None or response['model'] != MODEL
                    or r['provider_usage'] != response['usage'] or r['response_model'] != response['model']):
                raise ValueError('accepted provider routing or costs differ')
            choices = response['choices']
            if len(choices) != 1 or choices[0]['finish_reason'] != 'tool_calls':
                raise ValueError('ambiguous body submission')
            message = choices[0]['message']
            if message['role'] != 'assistant' or len(message['tool_calls']) != 1:
                raise ValueError('body completion format differs')
            call = message['tool_calls'][0]
            if call['type'] != 'function' or call['function']['name'] != TOOL['function']['name']:
                raise ValueError('wrong body submission tool')
            value = validate_population(_strict_json(call['function']['arguments']))
            if value != read(directory/'submission.json') or r['submission_sha256'] != sha(directory/'submission.json'):
                raise ValueError('validated body submission differs')
        elif (directory/'submission.json').exists():
            raise ValueError('rejected proposal retained a submission')
        calls.append({'path': directory.relative_to(out).as_posix(), 'claim_sha256': claim['sha256'],
                      'status': r['status'], 'tokens': tokens, 'wall_s': r['wall_s']})
    if set(locations) != {e['claim']['sha256'] for e in budget['attempts']}:
        raise ValueError('unaccounted proposal location or claim')
    return {'schema': 'joint-recovery-generation-audit-v1', 'snapshot_verified': True,
            'budget': budget, 'model_attempts_verified': len(calls), 'calls': calls,
            'known_tokens': sum(c['tokens']['total_tokens'] for c in calls if c['tokens']),
            'unknown_token_attempts': sum(c['tokens'] is None for c in calls),
            'auditor_sha256': sha(__file__),
            'scope': 'Generation request/response/validation/cost audit; prompt provenance and selection audited by study.'}
