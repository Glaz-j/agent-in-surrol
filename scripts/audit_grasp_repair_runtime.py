"""Separate transport completion from valid execution of every recovery call."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new


def audit(root, primary):
    proof = verify_seal(read(primary))
    if not proof['complete_accounting']: raise ValueError('complete native audit required')
    for p, h in proof['raw_inputs'].items():
        if sha(root/p) != h: raise ValueError('native evidence drift')
    rows = []
    for row in proof['records']:
        directory = root/row['arm']/row['case']
        trace = read(directory/'public_trace.json'); messages = read(directory/'native_runtime/messages.json')
        exceptions = [{'trace_index': i, 'name': c['name'], 'arguments': c['arguments'],
                       'exception_type': c['exception_type'], 'step': c['before'][0]['step']}
                      for i, c in enumerate(trace) if 'exception_type' in c]
        rejected = []
        for i, message in enumerate(messages):
            if message.get('role') != 'tool': continue
            payload = json.loads(message['content'])
            if payload.get('ok') is False:
                rejected.append({'message_index': i, 'payload': payload})
        rows.append({'arm': row['arm'], 'case': row['case'], 'transport_qualified': row['qualified'],
            'successful_task': row['success'], 'valid_program_execution': bool(row['qualified'] and not exceptions and not rejected),
            'primitive_exceptions': exceptions, 'rejected_tool_responses': rejected})
    return seal({'schema': 'recovery-program-runtime-audit-v1', 'implementation_sha256': sha(__file__),
        'primary_audit': primary.relative_to(ROOT).as_posix(), 'primary_audit_sha256': sha(primary),
        'complete_accounting': True, 'valid_program_execution': all(r['valid_program_execution'] for r in rows),
        'invalid_program_cases': [r['arm']+'/'+r['case'] for r in rows if not r['valid_program_execution']],
        'rows': rows, 'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'A settled recorded-response transport may continue after a rejected Python cell. Such attempts remain charged but cannot establish effectiveness of the rejected repair body.'})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True); p.add_argument('--audit', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True); a = p.parse_args()
    result = audit(a.root.resolve(), a.audit.resolve()); write_new(a.out, result)
    print(json.dumps({k: result[k] for k in ('valid_program_execution', 'invalid_program_cases')}), flush=True)


if __name__ == '__main__': main()
