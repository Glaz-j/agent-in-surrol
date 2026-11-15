"""Revalidate both unchanged Astra responses under a bounded-field revision."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.recovery_binding_learning.validation_v2 import revision
from scripts import run_binding_policy_generation as original

SOURCE = ROOT/'runs/recovery-binding-policy-generation-v1-20261116'
PROOF = ROOT/'results/recovery-binding-policy-generation-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-binding-validation-v2.md'


def implementation():
    return {'original': original.implementation(), 'revision': {
        p.relative_to(ROOT).as_posix(): sha(p) for p in
        (Path(__file__), ROOT/'repro/recovery_binding_learning/validation_v2.py')}}


def check_source():
    m = original.verify(SOURCE, True)
    proof = verify_seal(read(PROOF))
    if not (proof['complete_accounting'] and proof['manifest_sha256'] == m['sha256']
            and proof['terminal_sha256'] == sha(SOURCE/'results.json')
            and proof['auditor_sha256'] == sha(ROOT/'scripts/run_binding_policy_generation.py')):
        raise ValueError('complete original proposal audit required')
    return m


def material():
    m = check_source()
    examples = read(SOURCE/'feedback.json')['inputs']
    result = {}; submissions = {}; apps = {}; decisions = []
    for branch in original.BRANCHES:
        folder = SOURCE/'proposals'/branch
        previous = read(folder/'result.json')
        if sha(folder/'response.body') != previous['response_sha256']:
            raise ValueError('original response changed')
        response = json.loads((folder/'response.body').read_text(encoding='utf-8'))
        calls = response['choices'][0]['message']['tool_calls']
        if len(calls) != 1 or calls[0]['function']['name'] != original.TOOL['function']['name']:
            raise ValueError('unexpected original submission envelope')
        value = json.loads(calls[0]['function']['arguments'])
        submissions[branch] = value
        try:
            with revision():
                original.validate_population(value, examples)
                compiled = original.compile_all(SOURCE, m, value)
                operations = [[original.evaluate(p['policy_body'], x) for x in examples]
                              for p in value['policies']]
            for index, group in compiled.items():
                for pid, app in group.items():
                    apps[f'{branch}/{index}/{pid}.json'] = app
            for index, (policy, ops) in enumerate(zip(value['policies'], operations)):
                fixed = [x['branches'][1]['operations'] for x in read(SOURCE/'feedback.json')['paired_outcomes']]
                decisions.append({'branch': branch, 'policy_index': index, 'id': policy['id'],
                    'operations': ops, 'same_as_fixed_partial_inputs': sum(a == b for a,b in zip(ops,fixed))})
            result[branch] = {'status': 'accepted_v2', 'original_status': previous['status']}
        except Exception as exc:
            result[branch] = {'status': 'rejected_v2', 'original_status': previous['status'],
                             'error_type': type(exc).__name__, 'error': str(exc)}
    return result, submissions, apps, decisions


def prepare(out):
    result, submissions, apps, decisions = material()
    out.mkdir(parents=True, exist_ok=False)
    for branch, value in submissions.items(): write_new(out/'submissions'/f'{branch}.json', value)
    for rel, app in apps.items(): write_new(out/'compiled'/rel, app)
    write_new(out/'decisions.json', decisions)
    external = [PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json']
    external += [SOURCE/'proposals'/branch/name for branch in original.BRANCHES
                 for name in ('response.body', 'result.json', 'request.body.json')]
    write_new(out/'manifest.json', seal({'schema': 'binding-policy-revalidation-v2',
        'implementation': implementation(),
        'inputs': {p.relative_to(out).as_posix(): sha(p) for p in out.rglob('*') if p.is_file()},
        'external_inputs': {p.relative_to(ROOT).as_posix(): sha(p) for p in external},
        'dispositions': result, 'new_model_calls': 0, 'native_attempts': 0,
        'inherited_model_calls': 2, 'inherited_reported_tokens': 18834,
        'scope': 'Post-generation bounded-input compatibility revision; unchanged original bodies, no native benefit or transfer claim.'}))
    print(json.dumps(result))


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if m['implementation'] != implementation(): raise ValueError('implementation drift')
    for root, files in ((out,m['inputs']), (ROOT,m['external_inputs'])):
        for p,h in files.items():
            if sha(root/p) != h: raise ValueError('revalidation evidence drift')
    if reconstruct:
        result, submissions, apps, decisions = material()
        if result != m['dispositions'] or decisions != read(out/'decisions.json'):
            raise ValueError('revalidation differs')
        for branch, value in submissions.items():
            if value != read(out/'submissions'/f'{branch}.json'): raise ValueError('model output changed')
        actual = {p.relative_to(out/'compiled').as_posix() for p in (out/'compiled').rglob('*.json')}
        if actual != set(apps): raise ValueError('compiled coverage differs')
        for rel, app in apps.items():
            if digest(app) != digest(read(out/'compiled'/rel)): raise ValueError('compiled source differs')
    return m


def audit(out, destination):
    m = verify(out, True)
    accepted = sum(x['status'] == 'accepted_v2' for x in m['dispositions'].values())
    report = seal({'schema': 'binding-policy-revalidation-audit-v2', 'audit_valid': True,
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'accepted_requests': accepted, 'candidate_policies': 2*accepted,
        'dispositions': m['dispositions'], 'original_audit_sha256': sha(PROOF),
        'policy_bytes_unchanged': True, 'new_model_calls': 0, 'native_attempts': 0,
        'inherited_model_calls': 2, 'inherited_reported_tokens': 18834,
        'training_decisions': read(out/'decisions.json'), 'scope': m['scope']})
    write_new(destination, report)
    print(json.dumps({k:report[k] for k in ('audit_valid','accepted_requests','candidate_policies')}))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, required=True); p.add_argument('--audit', type=Path)
    args = p.parse_args(); out = args.out.resolve()
    if not out.is_relative_to(ROOT/'runs'): raise ValueError('repository run required')
    if args.audit:
        dest = args.audit.resolve()
        if not dest.is_relative_to(ROOT/'results'): raise ValueError('repository report required')
        audit(out,dest)
    else: prepare(out)


if __name__ == '__main__': main()
