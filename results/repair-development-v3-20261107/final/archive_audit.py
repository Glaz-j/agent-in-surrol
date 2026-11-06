"""Archive-only final audit; call only after the live campaign has terminated."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--revision', required=True)
parser.add_argument('--repo-root', type=Path, default=Path.cwd())
args = parser.parse_args()
root = args.repo_root.resolve()
assert (root / '.git').exists()
revision = subprocess.check_output(['git', 'rev-parse', '--verify', args.revision + '^{commit}'], cwd=root, text=True).strip()
archive = root / ('_internal/archive-' + revision[:7] + '-repair-v3-final.tar')
target = archive.with_suffix('')
out = root / 'results/repair-development-v3-20261107/final'
assert not archive.exists() and not target.exists() and not out.exists()
subprocess.run(['git', 'archive', '--format=tar', '--output=' + str(archive), revision], cwd=root, check=True)
target.mkdir()
with tarfile.open(archive) as stream:
    stream.extractall(target, filter='data')
sys.path.insert(0, str(target))
from scripts import report_repair_suite, report_astra_suite
from repro.repair import audit
assert all(Path(m.__file__).resolve().is_relative_to(target.resolve()) for m in (report_repair_suite, report_astra_suite, audit))

class ArchiveOnlyAudit(report_repair_suite.Audit):
    def external(self, ref):
        path = super().external(ref).resolve()
        assert path.is_relative_to(target.resolve()), 'external path escaped archive'
        return path
    def load(self, relative):
        assert (self.root / relative).resolve().is_relative_to(target.resolve())
        return super().load(relative)
    def raw(self, relative):
        assert (self.root / relative).resolve().is_relative_to(target.resolve())
        return super().raw(relative)

suite = target / 'runs/repair-development-v3-20261107'
summary = json.loads((suite / 'summary.json').read_bytes())
assert summary['complete'] is True and summary['audited_final_slots'] == 720
assert summary['audited_logical_slots'] == 1260 and not (suite / 'stop.json').exists()
checked = ArchiveOnlyAudit(suite, target).run()
diagnostic = root / ('_internal/repair-v3-final-audit-' + revision[:7] + '.json')
assert not diagnostic.exists()
diagnostic.write_bytes((json.dumps(checked, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode())
assert checked['complete_valid'] is True and checked['fake'] is False and not checked['errors'] and checked['stop'] is None
assert checked['manifest_sha256'] == '3b68cabe1553b8d984c25bab3154f2d345f1765425188bf9ec1b56eaa0cc45f5'
assert checked['verified_terminal_slots'] == 30 and checked['recorded_logical_files'] == 1260
for phase, count in (('bootstrap', 120), ('search', 420), ('final', 720)):
    assert checked['logical'][phase]['audited'] == count
assert checked['generation_cost']['physical_attempt_records'] == 30
assert checked['generation_cost']['verified_records'] == 30
assert checked['generation_cost']['http_attempts_known_lower_bound'] == 30
assert checked['generation_cost']['unknown_cost_records'] == 0
assert checked['generation_cost']['tokens']['total_tokens'] == 507516
assert not any(n in sys.modules for n in ('pybullet', 'gym', 'numpy', 'httpx', 'requests', 'openai'))
out.mkdir(parents=True, exist_ok=False)
(out / 'report.json').write_bytes(diagnostic.read_bytes())
(out / 'report.md').write_bytes(report_repair_suite.markdown(checked).encode())
physical = [json.loads(p.read_bytes()) for p in (suite / 'physical').glob('*.json')]
by_origin = {}
for label, predicate in (('bootstrap', lambda r: r['origin_slot_index'] == -1),
                         ('search_new', lambda r: 0 <= r['origin_slot_index'] < 30),
                         ('final_new', lambda r: r['origin_slot_index'] == 30)):
    rows = [r for r in physical if predicate(r)]
    by_origin[label] = {'physical_episodes': len(rows), 'environment_steps': sum(r['audit']['env_steps'] for r in rows)}
assert sum(r['physical_episodes'] for r in by_origin.values()) == len(physical)
with archive.open('rb') as stream:
    archive_sha = hashlib.file_digest(stream, 'sha256').hexdigest()
record = {
    'raw_evidence_commit': revision, 'archive_commit': revision, 'archive_sha256': archive_sha,
    'manifest_sha256': checked['manifest_sha256'], 'external_reads_restricted_to_archive': True,
    'archive_resolver_wrapper_changes_only_path_boundary': True,
    'wrapper_source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'reporter_source_sha256': checked['reporter_source_sha256'],
    'evidence_auditor_source_sha256': checked['evidence_auditor_source_sha256'],
    'report_sha256': hashlib.sha256((out / 'report.json').read_bytes()).hexdigest(),
    'physical_by_original_owner': by_origin,
    'new_model_requests_during_audit': 0, 'new_simulator_episodes_during_audit': 0,
    'simulator_or_http_modules_imported': False,
    'evaluation_split': 'development only; one optimization replicate',
    'live_process_completion_required_before_invocation': True,
}
(out / 'archive-verification.json').write_bytes((json.dumps(record, indent=2, ensure_ascii=False) + '\n').encode())
print(json.dumps({'archive_commit': revision, 'complete_valid': checked['complete_valid'],
                  'methods': {k: v['successes'] for k, v in checked['methods'].items()},
                  'physical_by_original_owner': by_origin, 'archive_directory': str(target),
                  'report_path': str(out / 'report.json')}))
