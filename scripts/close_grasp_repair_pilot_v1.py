"""Close v1 from its completed native audit without repeating native attempts."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new
from scripts import run_grasp_repair_pilot as pilot
from scripts.audit_grasp_repair_runtime import audit as runtime_audit


def main():
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--root', type=Path, required=True)
    p.add_argument('--results', type=Path, required=True); a = p.parse_args()
    root, results = a.root.resolve(), a.results.resolve(); m = pilot.verify(root)
    native_path = results/'native-audit.json'; native = verify_seal(read(native_path))
    if native['manifest_sha256'] != m['sha256'] or native['terminal_sha256'] != sha(root/'results.json'):
        raise ValueError('completed native audit identity differs')
    runtime = runtime_audit(root, native_path); runtime_path = results/'runtime-audit.json'
    write_new(runtime_path, runtime)
    write_new(results/'final-audit.json', seal({'schema': 'multistep-regrasp-v1-error-closeout',
        'manifest_sha256': m['sha256'], 'auditor_sha256': sha(__file__),
        'native_audit_sha256': sha(native_path), 'runtime_audit_sha256': sha(runtime_path),
        'complete_accounting': native['complete_accounting'], 'comparison_valid': False,
        'valid_program_execution': runtime['valid_program_execution'],
        'invalid_program_cases': runtime['invalid_program_cases'],
        'costs': native['costs'], 'summaries': native['summaries'], 'learned_method_admitted': False,
        'original_report_error': 'The original final-report writer used relative native_audit.relative_to(absolute ROOT), after successfully writing the complete native audit. This separate closeout reuses it; no native attempt is repeated.',
        'scope': 'Rejected recovery commands are implementation failures; transport success is not valid physical recovery evidence.'}))
    print({'complete_accounting': native['complete_accounting'], 'invalid_program_cases': runtime['invalid_program_cases'], 'costs': native['costs']})


if __name__ == '__main__': main()
