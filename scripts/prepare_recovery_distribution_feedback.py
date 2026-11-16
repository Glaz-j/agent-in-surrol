"""Build complete feedback only after the frozen distribution audit finishes."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, digest, write_new
from repro.recovery_distribution_feedback.evidence import dataset, trajectory
from repro.recovery_distribution_feedback.packing import pack, unpack, key


def check_closed_cohort():
    run = ROOT/'runs/recovery-contact-refresh-screen-v1-20261116'
    proof_path = ROOT/'results/recovery-contact-refresh-screen-v1-20261116/final-audit.json'
    proof = verify_seal(read(proof_path)); m = verify_seal(read(run/'manifest.json'))
    if (not proof['complete_accounting'] or not proof['comparison_valid']
            or proof['manifest_sha256'] != m['sha256'] or proof['terminal_sha256'] != sha(run/'results.json')
            or proof['auditor_sha256'] != sha(ROOT/'scripts/run_recovery_contact_refresh_screen.py')):
        raise ValueError('complete valid closed cohort required')
    for path, expected in proof['raw_inputs'].items():
        if sha(run/path) != expected: raise ValueError('closed cohort evidence drift')
    cases = [{'case_index': i, 'program': c['program'], 'condition': 'fault' if c['parameters']['enabled'] else 'clean',
              'controllers': {a: {'trajectory': trajectory(run/a/c['id'])} for a in m['arms']}}
             for i, c in enumerate(m['cases'])]
    packed = pack(cases)
    if digest(unpack(packed)) != digest(cases): raise ValueError('native feedback round trip differs')
    return seal({'schema': 'distribution-feedback-native-round-trip-v1',
        'source_audit_sha256': sha(proof_path), 'source_manifest_sha256': m['sha256'],
        'implementation': {p.relative_to(ROOT).as_posix(): sha(p) for p in (
            Path(__file__), ROOT/'repro/recovery_distribution_feedback/evidence.py',
            ROOT/'repro/recovery_distribution_feedback/packing.py', ROOT/'repro/recovery_grasp_synthesis/feedback.py')},
        'native_trajectories': sum(len(c['controllers']) for c in cases),
        'round_trip_sha256': digest(cases), 'packed_sha256': digest(packed), 'lossless': True,
        'raw_bytes': len(key(cases).encode()), 'packed_bytes': len(key(packed).encode()),
        'unique_states': len(packed['states']), 'unique_trajectories': len(packed['trajectories']),
        'new_native_attempts': 0, 'new_model_calls': 0,
        'scope': 'Codec and recorded-pose extraction check on the completed 24-attempt historical cohort, not the ongoing 184-attempt distribution or a new synthesis result.'})

def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--out', type=Path, required=True)
    p.add_argument('--check-closed-cohort', action='store_true')
    a = p.parse_args(); data = check_closed_cohort() if a.check_closed_cohort else dataset(); write_new(a.out, data)
    print(json.dumps(data if a.check_closed_cohort else data['packing']), flush=True)

if __name__ == '__main__': main()
