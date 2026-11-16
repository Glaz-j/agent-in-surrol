"""Revalidate unchanged settled submissions after the monitor-scope correction."""
import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, digest, seal, verify_seal, write_new
from repro.repair.generation import _strict_json
from repro.recovery_suffix_synthesis import proposal
from repro.recovery_suffix_scope import validate, application
from repro.recovery_native_sources.registry import registered
from scripts import run_runtime_suffix_synthesis as original

BRANCHES = original.BRANCHES
dataset = original.dataset
SOURCE = ROOT/'runs/recovery-runtime-suffix-synthesis-v1-20261116'
PROOF = ROOT/'results/recovery-runtime-suffix-synthesis-v1-20261116/final-audit.json'
PROTOCOL = ROOT/'docs/recovery-runtime-suffix-scope-correction-v1.md'


def implementation():
    return {'original':original.implementation(), 'correction':{
        p.relative_to(ROOT).as_posix():sha(p) for p in
        (Path(__file__), ROOT/'repro/recovery_suffix_scope.py')}}


def prerequisite():
    m = original.verify(SOURCE)
    proof = verify_seal(read(PROOF))
    if (not proof['complete_accounting'] or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(SOURCE/'results.json')
            or proof['auditor_sha256'] != sha(original.__file__)
            or proof['generation_audit']['model_attempts_verified'] != 3):
        raise ValueError('settled original generation proof required')
    for path, expected in proof['raw_inputs'].items():
        if sha(SOURCE/path) != expected: raise ValueError('original raw evidence drift')
    return m, proof


def submission(branch):
    folder = SOURCE/'proposals'/branch
    result = read(folder/'result.json')
    if result['status'] == 'provider_error':
        return None
    if (result['http_status'] != 200 or result['error_stage'] not in (None, 'submission_validation')
            or sha(folder/'response.body') != result['response_sha256']):
        raise ValueError('original response not eligible for scope correction')
    payload = _strict_json((folder/'response.body').read_text(encoding='utf-8'))
    choices = payload['choices']
    if len(choices) != 1 or choices[0]['finish_reason'] != 'tool_calls':
        raise ValueError('complete unique submission required')
    message = choices[0]['message']; calls = message['tool_calls']
    if message['role'] != 'assistant' or len(calls) != 1 or calls[0]['type'] != 'function':
        raise ValueError('one assistant function call required')
    function = calls[0]['function']
    if function['name'] != original.TOOL['function']['name']: raise ValueError('wrong tool')
    value = _strict_json(function['arguments'])
    # Only monitor scope checking changes. Body/identifier/distinctness/branch
    # restrictions are the original population validator with corrected scope.
    with patch.object(proposal, 'validate', validate):
        proposal.validate_population(value, branch)
    return value


def compile_all(out, m, branch, value):
    refpath = out/'proposals'/branch/'submission.json'
    ref = {'path':refpath.relative_to(ROOT).as_posix(), 'sha256':sha(refpath)}
    rows, apps = [], {}
    with registered(original.interface.baseline.distribution.direct.replay.MAPPING):
        for index, item in enumerate(value['programs']):
            for pid in sorted({c['program'] for c in m['cases']}):
                row = {'branch':branch, 'candidate_index':index, 'candidate_id':item['id'], 'program':pid}
                path = f'compiled/{branch}/{index}/{pid}.json'
                try:
                    app = application(read(SOURCE/'parents'/f'{pid}.json'), ref,
                        body=item['repair_body'], monitor=item['monitor_expression'], masked=branch=='matched_blind')
                except (ValueError, TypeError, SyntaxError) as exc:
                    row.update(status='compilation_rejected', error_type=type(exc).__name__, reason=str(exc))
                else:
                    apps[path] = app
                    row.update(status='compiled', application_path=path, application_digest=digest(app))
                rows.append(row)
    return rows, apps


def prepare(out):
    m, proof = prerequisite()
    out.mkdir(parents=True, exist_ok=False)
    rows, proposals, files = [], {}, {}
    for branch in BRANCHES:
        old = read(SOURCE/'proposals'/branch/'result.json')
        result = {'original_status':old['status'], 'original_result_sha256':sha(SOURCE/'proposals'/branch/'result.json'),
            'new_model_calls':0, 'raw_response_sha256':old['response_sha256'],
            'scope':'Post-generation validator correction; original response and executable source unchanged.'}
        try:
            value = submission(branch)
        except (ValueError, KeyError, TypeError, SyntaxError) as exc:
            value = None
            result.update(status='invalid_proposal', error_type=type(exc).__name__, reason=str(exc))
        else:
            result['status'] = 'valid_proposal' if value is not None else old['status']
        if value is not None:
            write_new(out/'proposals'/branch/'submission.json', value)
            compiled, apps = compile_all(out, m, branch, value)
            rows.extend(compiled)
            for path, app in apps.items():
                write_new(out/path, app); files[path] = sha(out/path)
        write_new(out/'proposals'/branch/'result.json', result)
        proposals[branch] = {'status':result['status'], 'result_sha256':sha(out/'proposals'/branch/'result.json')}
    write_new(out/'compilations.json', rows)
    manifest = seal({'schema':'runtime-suffix-scope-readmission-v1', 'implementation':implementation(),
        'cases':m['cases'], 'branches':list(BRANCHES),
        'inputs':{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'external_inputs':{p.relative_to(ROOT).as_posix():sha(p) for p in (PROOF, PROTOCOL, SOURCE/'manifest.json', SOURCE/'results.json')},
        'new_model_calls':0, 'native_attempts':0,
        'scope':'Unchanged original submissions revalidated under scope-correct list-comprehension handling. Post-generation correction, no resampling; missing blind output remains missing. No efficacy or treatment-effect conclusion.'})
    write_new(out/'manifest.json', manifest)
    write_new(out/'results.json', {'status':'finished', 'manifest_sha256':manifest['sha256'],
        'proposals':proposals, 'compilations_sha256':sha(out/'compilations.json'), 'compiled_files':files})
    print(json.dumps({'prepared':True, 'compiled':len(files), 'proposals':proposals}), flush=True)


def verify(out, reconstruct=False):
    m = verify_seal(read(out/'manifest.json'))
    if (m['implementation'] != implementation() or m['branches'] != list(BRANCHES)
            or m['cases'] != read(SOURCE/'manifest.json')['cases'] or m['new_model_calls'] != 0
            or m['native_attempts'] != 0): raise ValueError('readmission implementation drift')
    for root, table in ((out, m['inputs']), (ROOT, m['external_inputs'])):
        for path, expected in table.items():
            if sha(root/path) != expected: raise ValueError('readmission input drift')
    if reconstruct: prerequisite()
    return m


def audit(out, destination):
    m = verify(out, True); _, original_proof = prerequisite()
    terminal = read(out/'results.json')
    if (terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['compilations_sha256'] != sha(out/'compilations.json')
            or set(terminal['proposals']) != set(BRANCHES)):
        raise ValueError('readmission terminal drift')
    rows, covered, accepted = [], set(), 0
    for branch in BRANCHES:
        result = read(out/'proposals'/branch/'result.json')
        old = read(SOURCE/'proposals'/branch/'result.json')
        if (result['original_status'] != old['status'] or result['raw_response_sha256'] != old['response_sha256']
                or result['original_result_sha256'] != sha(SOURCE/'proposals'/branch/'result.json')
                or result['new_model_calls'] != 0 or terminal['proposals'][branch] != {
                    'status':result['status'], 'result_sha256':sha(out/'proposals'/branch/'result.json')}):
            raise ValueError('original lineage drift')
        try:
            value = submission(branch)
        except (ValueError, KeyError, TypeError, SyntaxError) as exc:
            if result.get('error_type') != type(exc).__name__ or result.get('reason') != str(exc) or result['status'] != 'invalid_proposal':
                raise ValueError('rejection does not reconstruct')
            continue
        if value is None:
            if result['status'] != old['status']: raise ValueError('missing output replaced')
            continue
        if result['status'] != 'valid_proposal' or value != read(out/'proposals'/branch/'submission.json'):
            raise ValueError('submission differs from exact raw tool arguments')
        accepted += 1
        compiled, apps = compile_all(out, m, branch, value); rows.extend(compiled)
        for path, app in apps.items():
            if app != read(out/path) or sha(out/path) != terminal['compiled_files'][path]:
                raise ValueError('compiled candidate differs')
            covered.add(path)
    if rows != read(out/'compilations.json') or covered != set(terminal['compiled_files']):
        raise ValueError('compilation coverage differs')
    report = seal({'schema':'runtime-suffix-scope-readmission-audit-v1', 'complete_accounting':True,
        'manifest_sha256':m['sha256'], 'terminal_sha256':sha(out/'results.json'), 'auditor_sha256':sha(__file__),
        'original_generation_proof_sha256':sha(PROOF), 'accepted_requests':accepted, 'candidate_programs':accepted*2,
        'generation_audit':original_proof['generation_audit'], 'inherited_costs':original_proof['inherited_costs'],
        'compilations':rows, 'compiled':len(covered), 'native_attempts':0, 'new_model_calls':0,
        'raw_inputs':{p.relative_to(out).as_posix():sha(p) for p in sorted(out.rglob('*')) if p.is_file()},
        'scope':m['scope'], 'learned_method_admitted':False})
    write_new(destination, report)
    print(json.dumps({k:report[k] for k in ('complete_accounting','accepted_requests','candidate_programs','compiled','new_model_calls')}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--prepare', action='store_true'); group.add_argument('--audit', type=Path)
    args = parser.parse_args()
    if args.prepare: prepare(args.out.resolve())
    else: audit(args.out.resolve(), args.audit.resolve())
